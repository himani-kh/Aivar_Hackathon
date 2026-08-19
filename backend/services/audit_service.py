from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from backend.models import AuditLog


def log_action_event(
    db: Session,
    agent_id: str,
    session_id: str,
    tool: str,
    parameters: Dict[str, Any],
    decision: str,
    execution_status: str,
    matched_rule: Optional[str] = None,
    execution_result: Optional[Any] = None,
    error: Optional[str] = None,
) -> AuditLog:
    """Create and persist an audit record in the database."""
    # Sanitize parameters (ensure JSON serializable)
    sanitized_params = dict(parameters) if parameters else {}

    audit_entry = AuditLog(
        agent_id=agent_id,
        session_id=session_id,
        tool=tool,
        parameters=sanitized_params,
        matched_rule=matched_rule,
        decision=decision,
        execution_status=execution_status,
        execution_result=execution_result,
        error=error,
    )
    db.add(audit_entry)
    db.commit()
    db.refresh(audit_entry)
    return audit_entry


def query_audit_logs(
    db: Session,
    agent_id: Optional[str] = None,
    decision: Optional[str] = None,
    tool: Optional[str] = None,
    limit: int = 100,
) -> List[AuditLog]:
    """Retrieve audit records with optional filtering."""
    query = db.query(AuditLog)

    if agent_id:
        query = query.filter(AuditLog.agent_id == agent_id)
    if decision:
        query = query.filter(AuditLog.decision == decision)
    if tool:
        query = query.filter(AuditLog.tool == tool)

    return query.order_by(AuditLog.timestamp.desc()).limit(limit).all()
