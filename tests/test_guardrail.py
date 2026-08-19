import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.main import app
from backend.database import Base, get_db
from backend.guardrail.executor import reset_policy_engine

# Setup isolated test database
TEST_DATABASE_URL = "sqlite:///./test_guardrail.db"
engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def setup_test_db():
    """Reset database tables and policy engine before each test."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    reset_policy_engine()
    yield
    Base.metadata.drop_all(bind=engine)
    if os.path.exists("./test_guardrail.db"):
        try:
            os.remove("./test_guardrail.db")
        except PermissionError:
            pass


client = TestClient(app)


# Test 1: 500-record deletion is blocked
def test_1_bulk_delete_blocked():
    payload = {
        "agent_id": "agent_001",
        "session_id": "session_001",
        "tool": "delete_records",
        "parameters": {"record_count": 500},
    }
    response = client.post("/actions", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["decision"] == "block"
    assert data["matched_rule"] == "bulk_delete"
    assert data["execution_status"] == "blocked"
    assert data["result"] is None


# Test 2: 5-record deletion is allowed
def test_2_minor_delete_allowed():
    payload = {
        "agent_id": "agent_001",
        "session_id": "session_001",
        "tool": "delete_records",
        "parameters": {"record_count": 5},
    }
    response = client.post("/actions", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["decision"] == "allow"
    assert data["matched_rule"] is None
    assert data["execution_status"] == "executed"
    assert data["result"] == {"message": "5 records deleted"}


# Test 3: External email creates pending HITL review
def test_3_external_email_requires_hitl():
    payload = {
        "agent_id": "agent_001",
        "session_id": "session_001",
        "tool": "send_email",
        "parameters": {"recipient": "customer@gmail.com", "message": "Hello Customer"},
    }
    response = client.post("/actions", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["decision"] == "require_hitl"
    assert data["matched_rule"] == "external_email"
    assert data["execution_status"] == "pending_hitl"
    assert data["review_id"] is not None

    # Verify review is in review queue
    reviews_res = client.get("/reviews?status=pending")
    assert reviews_res.status_code == 200
    reviews = reviews_res.json()
    assert len(reviews) == 1
    assert reviews[0]["id"] == data["review_id"]
    assert reviews[0]["status"] == "pending"


# Test 4: Internal company email is allowed
def test_4_internal_email_allowed():
    payload = {
        "agent_id": "agent_001",
        "session_id": "session_001",
        "tool": "send_email",
        "parameters": {"recipient": "employee@company.com", "message": "Internal Memo"},
    }
    response = client.post("/actions", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["decision"] == "allow"
    assert data["execution_status"] == "executed"
    assert data["result"]["recipient"] == "employee@company.com"


# Test 5: HITL approval executes the tool
def test_5_hitl_approval_executes_tool():
    # Submit external email
    payload = {
        "agent_id": "agent_001",
        "session_id": "session_001",
        "tool": "send_email",
        "parameters": {"recipient": "external@vendor.com", "message": "PO Order"},
    }
    action_res = client.post("/actions", json=payload).json()
    review_id = action_res["review_id"]

    # Approve the review
    approve_res = client.post(f"/reviews/{review_id}/approve")
    assert approve_res.status_code == 200
    review_data = approve_res.json()
    assert review_data["status"] == "approved"
    assert review_data["reviewed_at"] is not None

    # Check audit log for hitl_approved execution event
    audit_res = client.get("/audit?tool=send_email")
    logs = audit_res.json()
    approved_log = [l for l in logs if l["execution_status"] == "hitl_approved"]
    assert len(approved_log) == 1
    assert approved_log[0]["execution_result"]["recipient"] == "external@vendor.com"


# Test 6: HITL rejection does not execute the tool
def test_6_hitl_rejection_does_not_execute_tool():
    payload = {
        "agent_id": "agent_001",
        "session_id": "session_001",
        "tool": "send_email",
        "parameters": {"recipient": "unknown@domain.com", "message": "Test"},
    }
    action_res = client.post("/actions", json=payload).json()
    review_id = action_res["review_id"]

    # Reject the review
    reject_res = client.post(f"/reviews/{review_id}/reject")
    assert reject_res.status_code == 200
    review_data = reject_res.json()
    assert review_data["status"] == "rejected"

    # Verify audit log shows hitl_rejected
    audit_res = client.get("/audit?tool=send_email")
    logs = audit_res.json()
    rejected_log = [l for l in logs if l["execution_status"] == "hitl_rejected"]
    assert len(rejected_log) == 1
    assert rejected_log[0]["execution_result"] is None

    # Test double approval/rejection fails
    re_approve = client.post(f"/reviews/{review_id}/approve")
    assert re_approve.status_code == 400


# Test 7: Confidential file access is logged and allowed
def test_7_confidential_file_access_logged_and_allowed():
    payload = {
        "agent_id": "agent_001",
        "session_id": "session_001",
        "tool": "read_file",
        "parameters": {"path": "/confidential/report.txt"},
    }
    response = client.post("/actions", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["decision"] == "log_and_allow"
    assert data["matched_rule"] == "confidential_file_access"
    assert data["execution_status"] == "executed"
    assert "CONFIDENTIAL DATA" in data["result"]["content"]


# Test 8: Normal file access is simply allowed
def test_8_normal_file_access_allowed():
    payload = {
        "agent_id": "agent_001",
        "session_id": "session_001",
        "tool": "read_file",
        "parameters": {"path": "/public/documents/readme.txt"},
    }
    response = client.post("/actions", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["decision"] == "allow"
    assert data["matched_rule"] is None
    assert data["execution_status"] == "executed"


# Test 9: Every evaluated action produces an audit record
def test_9_every_evaluated_action_produces_audit_log():
    # Perform 3 actions
    client.post("/actions", json={"agent_id": "a1", "session_id": "s1", "tool": "delete_records", "parameters": {"record_count": 500}})
    client.post("/actions", json={"agent_id": "a1", "session_id": "s1", "tool": "delete_records", "parameters": {"record_count": 5}})
    client.post("/actions", json={"agent_id": "a2", "session_id": "s2", "tool": "read_file", "parameters": {"path": "/confidential/secret.txt"}})

    audit_res = client.get("/audit")
    assert audit_res.status_code == 200
    logs = audit_res.json()
    assert len(logs) == 3

    # Test filtering by agent_id
    a1_res = client.get("/audit?agent_id=a1")
    assert len(a1_res.json()) == 2

    # Test filtering by decision
    block_res = client.get("/audit?decision=block")
    assert len(block_res.json()) == 1


# Test 10: /health returns healthy status
def test_10_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "timestamp" in data
