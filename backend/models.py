from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime, JSON, Text
from backend.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=utc_now, index=True)
    agent_id = Column(String, index=True, nullable=False)
    session_id = Column(String, index=True, nullable=False)
    tool = Column(String, index=True, nullable=False)
    parameters = Column(JSON, nullable=False)
    matched_rule = Column(String, nullable=True)
    decision = Column(String, nullable=False)  # allow, block, require_hitl, log_and_allow
    execution_status = Column(String, nullable=False)  # executed, blocked, pending_hitl, hitl_approved, hitl_rejected, error
    execution_result = Column(JSON, nullable=True)
    error = Column(Text, nullable=True)


class ReviewRequest(Base):
    __tablename__ = "review_requests"

    id = Column(Integer, primary_key=True, index=True)
    agent_id = Column(String, index=True, nullable=False)
    session_id = Column(String, index=True, nullable=False)
    tool = Column(String, index=True, nullable=False)
    parameters = Column(JSON, nullable=False)
    matched_rule = Column(String, nullable=False)
    reason = Column(String, nullable=False)
    status = Column(String, default="pending", index=True)  # pending, approved, rejected
    created_at = Column(DateTime, default=utc_now, nullable=False)
    reviewed_at = Column(DateTime, nullable=True)
