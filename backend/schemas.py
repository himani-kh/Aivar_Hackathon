from datetime import datetime
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field, ConfigDict


class ActionRequest(BaseModel):
    agent_id: str = Field(..., description="Unique ID of the AI agent")
    session_id: str = Field(..., description="Active session ID")
    tool: str = Field(..., description="Name of the tool to execute")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Parameters for the tool")


class DeleteRecordsParams(BaseModel):
    record_count: int = Field(..., description="Number of records to delete", gt=0)


class SendEmailParams(BaseModel):
    recipient: str = Field(..., description="Email address of the recipient")
    message: str = Field(..., description="Email message body")


class ReadFileParams(BaseModel):
    path: str = Field(..., description="File path to read")


class ActionResponse(BaseModel):
    agent_id: str
    session_id: str
    tool: str
    decision: str  # allow, block, require_hitl, log_and_allow
    matched_rule: Optional[str] = None
    reason: Optional[str] = None
    review_id: Optional[int] = None
    execution_status: str
    result: Optional[Any] = None
    error: Optional[str] = None


class ReviewResponse(BaseModel):
    id: int
    agent_id: str
    session_id: str
    tool: str
    parameters: Dict[str, Any]
    matched_rule: str
    reason: str
    status: str  # pending, approved, rejected
    created_at: datetime
    reviewed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class AuditLogResponse(BaseModel):
    id: int
    timestamp: datetime
    agent_id: str
    session_id: str
    tool: str
    parameters: Dict[str, Any]
    matched_rule: Optional[str] = None
    decision: str
    execution_status: str
    execution_result: Optional[Any] = None
    error: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class LLMTranslateRequest(BaseModel):
    prompt: str = Field(..., description="Natural language request")
    agent_id: str = Field(default="agent_001")
    session_id: str = Field(default="session_001")
