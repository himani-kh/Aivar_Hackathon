from typing import Optional, List
from datetime import datetime, timezone
from fastapi import FastAPI, Depends, HTTPException, status, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from backend.database import init_db, get_db
from backend.schemas import (
    ActionRequest,
    ActionResponse,
    ReviewResponse,
    AuditLogResponse,
    LLMTranslateRequest,
)
from backend.guardrail.executor import execute_action
from backend.services.audit_service import query_audit_logs
from backend.services.review_service import (
    query_review_requests,
    approve_review_request,
    reject_review_request,
)
from backend.llm_translator import translate_prompt_to_action

# Initialize DB tables on module load
init_db()

app = FastAPI(
    title="Action Guardrail for AI Agents",
    description="Pre-execution governance layer intercepting and evaluating AI tool calls against declarative YAML policies.",
    version="1.0.0",
)

# Enable CORS for Streamlit or web integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["System"])
def health_check():
    """Health check endpoint returning system status."""
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service": "action-guardrail-backend",
    }


@app.post("/actions", response_model=ActionResponse, tags=["Guardrail"])
def submit_action(
    action: ActionRequest,
    db: Session = Depends(get_db),
):
    """Central entrypoint for all proposed AI agent tool calls.

    Evaluates proposed action against policy engine, logs audit record,
    and enforces governance decision (allow, block, require_hitl, log_and_allow).
    """
    return execute_action(action, db)


@app.post("/actions/llm", response_model=ActionResponse, tags=["Guardrail"])
def submit_llm_prompt(
    request: LLMTranslateRequest,
    db: Session = Depends(get_db),
):
    """Translate natural language prompt to structured action and run through guardrail."""
    structured_action = translate_prompt_to_action(
        prompt=request.prompt,
        agent_id=request.agent_id,
        session_id=request.session_id,
    )
    return execute_action(structured_action, db)


@app.get("/audit", response_model=List[AuditLogResponse], tags=["Audit"])
def get_audit_trail(
    agent_id: Optional[str] = Query(None, description="Filter by Agent ID"),
    decision: Optional[str] = Query(None, description="Filter by decision (allow, block, require_hitl, log_and_allow)"),
    tool: Optional[str] = Query(None, description="Filter by tool name"),
    limit: int = Query(100, ge=1, le=500, description="Max audit entries to return"),
    db: Session = Depends(get_db),
):
    """Retrieve audit records with optional filtering by agent_id, decision, or tool."""
    return query_audit_logs(db=db, agent_id=agent_id, decision=decision, tool=tool, limit=limit)


@app.get("/reviews", response_model=List[ReviewResponse], tags=["HITL Reviews"])
def list_reviews(
    status: Optional[str] = Query(None, description="Filter by status (pending, approved, rejected)"),
    db: Session = Depends(get_db),
):
    """List Human-in-the-loop review requests."""
    return query_review_requests(db=db, status=status)


@app.post("/reviews/{review_id}/approve", response_model=ReviewResponse, tags=["HITL Reviews"])
def approve_review(
    review_id: int,
    db: Session = Depends(get_db),
):
    """Approve pending HITL review and execute the original tool call.

    Rejects requests that are not in 'pending' status or not found.
    """
    try:
        review, result = approve_review_request(db, review_id)
        return review
    except ValueError as val_err:
        err_msg = str(val_err)
        if "not found" in err_msg.lower():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=err_msg)
        else:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=err_msg)


@app.post("/reviews/{review_id}/reject", response_model=ReviewResponse, tags=["HITL Reviews"])
def reject_review(
    review_id: int,
    db: Session = Depends(get_db),
):
    """Reject pending HITL review without executing the tool."""
    try:
        review = reject_review_request(db, review_id)
        return review
    except ValueError as val_err:
        err_msg = str(val_err)
        if "not found" in err_msg.lower():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=err_msg)
        else:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=err_msg)
