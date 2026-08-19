from datetime import datetime, timezone
from typing import Optional, List, Tuple, Any
from sqlalchemy.orm import Session
from backend.models import ReviewRequest, utc_now
from backend.tools.registry import get_tool_function
from backend.services.audit_service import log_action_event


def create_review_request(
    db: Session,
    agent_id: str,
    session_id: str,
    tool: str,
    parameters: dict,
    matched_rule: str,
    reason: str,
) -> ReviewRequest:
    """Create a pending human-in-the-loop review request."""
    review = ReviewRequest(
        agent_id=agent_id,
        session_id=session_id,
        tool=tool,
        parameters=parameters,
        matched_rule=matched_rule,
        reason=reason,
        status="pending",
        created_at=utc_now(),
    )
    db.add(review)
    db.commit()
    db.refresh(review)
    return review


def query_review_requests(
    db: Session,
    status: Optional[str] = None,
) -> List[ReviewRequest]:
    """Retrieve review requests filtered by status."""
    query = db.query(ReviewRequest)
    if status:
        query = query.filter(ReviewRequest.status == status)
    return query.order_by(ReviewRequest.created_at.desc()).all()


def approve_review_request(db: Session, review_id: int) -> Tuple[ReviewRequest, Any]:
    """Approve a pending review request and execute the original tool call.

    Prevents double execution or re-approval.
    """
    review = db.query(ReviewRequest).filter(ReviewRequest.id == review_id).first()
    if not review:
        raise ValueError(f"Review request #{review_id} not found")

    if review.status != "pending":
        raise ValueError(f"Review request #{review_id} is already '{review.status}' and cannot be processed again")

    # Update review status
    review.status = "approved"
    review.reviewed_at = utc_now()
    db.commit()

    # Execute original tool call
    try:
        tool_func = get_tool_function(review.tool)
        execution_result = tool_func(**review.parameters)
        execution_status = "hitl_approved"
        error_msg = None
    except Exception as e:
        execution_result = None
        execution_status = "error"
        error_msg = str(e)

    # Record audit log for the approval execution
    log_action_event(
        db=db,
        agent_id=review.agent_id,
        session_id=review.session_id,
        tool=review.tool,
        parameters=review.parameters,
        decision="require_hitl",
        matched_rule=review.matched_rule,
        execution_status=execution_status,
        execution_result=execution_result,
        error=error_msg,
    )

    db.refresh(review)
    return review, execution_result


def reject_review_request(db: Session, review_id: int) -> ReviewRequest:
    """Reject a pending review request without executing the tool."""
    review = db.query(ReviewRequest).filter(ReviewRequest.id == review_id).first()
    if not review:
        raise ValueError(f"Review request #{review_id} not found")

    if review.status != "pending":
        raise ValueError(f"Review request #{review_id} is already '{review.status}' and cannot be processed again")

    review.status = "rejected"
    review.reviewed_at = utc_now()
    db.commit()

    # Record audit log for rejection
    log_action_event(
        db=db,
        agent_id=review.agent_id,
        session_id=review.session_id,
        tool=review.tool,
        parameters=review.parameters,
        decision="require_hitl",
        matched_rule=review.matched_rule,
        execution_status="hitl_rejected",
        execution_result=None,
        error="Execution rejected by human reviewer",
    )

    db.refresh(review)
    return review
