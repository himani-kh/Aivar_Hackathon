from typing import Optional
from sqlalchemy.orm import Session
from backend.schemas import ActionRequest, ActionResponse
from backend.guardrail.policy_loader import load_policies
from backend.guardrail.evaluator import PolicyEngine
from backend.tools.registry import get_tool_function, validate_tool_params
from backend.services.audit_service import log_action_event
from backend.services.review_service import create_review_request

# Global PolicyEngine instance loaded at startup
_policy_engine: Optional[PolicyEngine] = None


def get_policy_engine() -> PolicyEngine:
    global _policy_engine
    if _policy_engine is None:
        policies = load_policies()
        _policy_engine = PolicyEngine(policies)
    return _policy_engine


def reset_policy_engine(policy_path: Optional[str] = None):
    """Reload policy engine (used primarily in testing or configuration changes)."""
    global _policy_engine
    policies = load_policies(policy_path)
    _policy_engine = PolicyEngine(policies)


def execute_action(action: ActionRequest, db: Session) -> ActionResponse:
    """Central entrypoint for all proposed agent tool executions.

    1. Validates tool name and parameters.
    2. Evaluates action against governance policies.
    3. Records audit log.
    4. Enforces decision (allow, block, require_hitl, log_and_allow).
    5. Returns structured ActionResponse.
    """
    # 1. Parameter and tool validation
    try:
        validated_params = validate_tool_params(action.tool, action.parameters)
        tool_func = get_tool_function(action.tool)
    except ValueError as val_err:
        error_msg = str(val_err)
        log_action_event(
            db=db,
            agent_id=action.agent_id,
            session_id=action.session_id,
            tool=action.tool,
            parameters=action.parameters,
            decision="block",
            execution_status="error",
            error=error_msg,
        )
        return ActionResponse(
            agent_id=action.agent_id,
            session_id=action.session_id,
            tool=action.tool,
            decision="block",
            reason=f"Validation failed: {error_msg}",
            execution_status="error",
            error=error_msg,
        )

    # 2. Policy Evaluation
    engine = get_policy_engine()
    eval_result = engine.evaluate(action.tool, validated_params)
    decision = eval_result.decision
    matched_rule = eval_result.matched_rule
    reason = eval_result.reason

    # 3. Decision Enforcement

    # Option A: BLOCK
    if decision == "block":
        log_action_event(
            db=db,
            agent_id=action.agent_id,
            session_id=action.session_id,
            tool=action.tool,
            parameters=validated_params,
            decision="block",
            matched_rule=matched_rule,
            execution_status="blocked",
            error=reason,
        )
        return ActionResponse(
            agent_id=action.agent_id,
            session_id=action.session_id,
            tool=action.tool,
            decision="block",
            matched_rule=matched_rule,
            reason=reason,
            execution_status="blocked",
        )

    # Option B: REQUIRE_HITL
    elif decision == "require_hitl":
        review = create_review_request(
            db=db,
            agent_id=action.agent_id,
            session_id=action.session_id,
            tool=action.tool,
            parameters=validated_params,
            matched_rule=matched_rule or "external_email",
            reason=reason or "Human approval required",
        )
        log_action_event(
            db=db,
            agent_id=action.agent_id,
            session_id=action.session_id,
            tool=action.tool,
            parameters=validated_params,
            decision="require_hitl",
            matched_rule=matched_rule,
            execution_status="pending_hitl",
        )
        return ActionResponse(
            agent_id=action.agent_id,
            session_id=action.session_id,
            tool=action.tool,
            decision="require_hitl",
            matched_rule=matched_rule,
            reason=reason,
            review_id=review.id,
            execution_status="pending_hitl",
        )

    # Option C: ALLOW or LOG_AND_ALLOW
    elif decision in ("allow", "log_and_allow"):
        try:
            result = tool_func(**validated_params)
            execution_status = "executed"
            error_msg = None
        except Exception as e:
            result = None
            execution_status = "error"
            error_msg = str(e)

        log_action_event(
            db=db,
            agent_id=action.agent_id,
            session_id=action.session_id,
            tool=action.tool,
            parameters=validated_params,
            decision=decision,
            matched_rule=matched_rule,
            execution_status=execution_status,
            execution_result=result,
            error=error_msg,
        )

        return ActionResponse(
            agent_id=action.agent_id,
            session_id=action.session_id,
            tool=action.tool,
            decision=decision,
            matched_rule=matched_rule,
            reason=reason,
            execution_status=execution_status,
            result=result,
            error=error_msg,
        )

    else:
        # Fallback safeguard
        return ActionResponse(
            agent_id=action.agent_id,
            session_id=action.session_id,
            tool=action.tool,
            decision="block",
            reason=f"Unknown decision: {decision}",
            execution_status="error",
        )
