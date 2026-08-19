from typing import Dict, Any, Optional
from pydantic import BaseModel
from backend.guardrail.policy_loader import PolicyConfig, PolicyRule


class EvaluationResult(BaseModel):
    decision: str  # allow, block, require_hitl, log_and_allow
    matched_rule: Optional[str] = None
    reason: Optional[str] = None


def evaluate_condition(field_value: Any, operator: str, target_value: Any) -> bool:
    """Evaluate a single condition operator against field_value and target_value."""
    if field_value is None:
        return False

    operator = operator.lower()

    if operator == "greater_than":
        try:
            return float(field_value) > float(target_value)
        except (ValueError, TypeError):
            return False

    elif operator == "less_than":
        try:
            return float(field_value) < float(target_value)
        except (ValueError, TypeError):
            return False

    elif operator == "equals":
        return str(field_value).strip().lower() == str(target_value).strip().lower()

    elif operator == "contains":
        return str(target_value).lower() in str(field_value).lower()

    elif operator == "external_domain":
        # Extract domain from email (e.g. recipient="customer@gmail.com")
        val_str = str(field_value).strip().lower()
        target_domain = str(target_value).strip().lower()

        if "@" in val_str:
            domain = val_str.split("@")[-1]
        else:
            domain = val_str

        # Returns True if domain does NOT match expected internal domain
        return domain != target_domain

    return False


class PolicyEngine:
    def __init__(self, policy_config: Optional[PolicyConfig] = None):
        self.policy_config = policy_config

    def evaluate(self, tool: str, parameters: Dict[str, Any]) -> EvaluationResult:
        """Evaluate action parameters against loaded policies.

        Iterates through policy rules in order. The first matching rule determines
        the decision. If no rule matches, defaults to 'allow'.
        """
        if not self.policy_config or not self.policy_config.rules:
            return EvaluationResult(
                decision="allow",
                matched_rule=None,
                reason="Default allow (no policies configured)",
            )

        for rule in self.policy_config.rules:
            if rule.tool != tool:
                continue

            cond = rule.condition
            field_val = parameters.get(cond.field)

            if evaluate_condition(field_val, cond.operator, cond.value):
                return EvaluationResult(
                    decision=rule.action,
                    matched_rule=rule.id,
                    reason=rule.description,
                )

        return EvaluationResult(
            decision="allow",
            matched_rule=None,
            reason="Default allow (no policy matched)",
        )
