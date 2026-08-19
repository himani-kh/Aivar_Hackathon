# 🛡️ Action Guardrail for AI Agents

A lightweight, production-oriented pre-execution governance layer that intercepts AI agent tool calls and evaluates them against declarative YAML policies before allowing execution.

---

## 1. Problem Statement

Autonomous AI agents often attempt dangerous, sensitive, or high-risk actions (such as bulk data deletion, external email dispatch, or accessing confidential files) when calling underlying enterprise tools. Executing these tools directly without inspection creates security, compliance, and operational risks.

## 2. Proposed Solution

The **Action Guardrail** acts as a central proxy and policy enforcement point between AI agents and underlying tools. Every proposed tool call passes through a generic YAML policy engine before execution. Based on policy rules, the system enforces one of four outcomes:
- **`allow`**: Tool executes normally.
- **`block`**: Execution is rejected and blocked.
- **`require_hitl`**: Execution is held in a Human-in-the-Loop review queue until explicit approval/rejection.
- **`log_and_allow`**: Tool executes normally, and the governance rule match is recorded in the audit log.

---

## 3. Architecture

```text
  +-----------------------+
  | User / AI Simulator   |
  +-----------------------+
              |
              | (Proposed Action Request JSON)
              v
  +-------------------------------------------------------------+
  |                      Action Guardrail                       |
  |                                                             |
  |  1. Schema Validation (Pydantic)                            |
  |  2. Policy Evaluator (YAML Policy Engine)                   |
  |  3. Decision Enforcement (allow, block, require_hitl, etc.) |
  |  4. Audit Logger (SQLite / PostgreSQL)                      |
  +-------------------------------------------------------------+
         |                      |                      |
         | (allow /             | (block)              | (require_hitl)
         |  log_and_allow)      v                      v
         v              Execution Blocked     Review Queue (DB)
  +--------------+                                     |
  | Execute Tool |                                     | (Human Approval)
  +--------------+                                     v
         |                                    +------------------+
         +----------------------------------->|   Execute Tool   |
                                              +------------------+
```

---

## 4. Tech Stack

- **Language**: Python 3.10+
- **Backend API**: FastAPI + Uvicorn
- **Database**: SQLite with SQLAlchemy ORM (easily replaceable with PostgreSQL)
- **Governance Policies**: Declarative YAML
- **Frontend Dashboard**: Streamlit
- **Data Validation**: Pydantic v2
- **Testing**: pytest + FastAPI TestClient
- **Containerization**: Docker & Docker Compose

---

## 5. Project Structure

```text
action-guardrail/
│
├── backend/
│   ├── __init__.py
│   ├── database.py           # SQLAlchemy session & DB initialization
│   ├── models.py             # AuditLog & ReviewRequest ORM models
│   ├── schemas.py            # Pydantic schemas for actions, audit & reviews
│   ├── main.py               # FastAPI application & REST endpoints
│   ├── llm_translator.py     # Optional natural language translation module
│   │
│   ├── tools/                # Safe mock enterprise tools
│   │   ├── __init__.py
│   │   ├── delete_tool.py    # delete_records tool
│   │   ├── email_tool.py     # send_email tool
│   │   ├── file_tool.py      # read_file tool
│   │   └── registry.py       # Tool registry & parameter validator
│   │
│   ├── guardrail/            # Core governance policy engine
│   │   ├── __init__.py
│   │   ├── policy_loader.py  # Loads YAML policy rules
│   │   ├── evaluator.py      # Generic condition evaluator & operators
│   │   └── executor.py       # Central execute_action() guarded execution
│   │
│   └── services/
│       ├── __init__.py
│       ├── audit_service.py  # Audit logging CRUD operations
│       └── review_service.py # HITL queue management (list, approve, reject)
│
├── frontend/
│   └── app.py                # Streamlit interactive dashboard
│
├── policies/
│   └── policy.yaml           # Declarative governance rules
│
├── tests/
│   ├── __init__.py
│   └── test_guardrail.py     # 10 mandatory pytest test cases
│
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## 6. Setup Instructions

1. **Clone repository & navigate to project folder**:
   ```bash
   cd action-guardrail
   ```

2. **Create virtual environment & activate**:
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On Linux/macOS:
   source venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   python -m pip install -r requirements.txt
   ```

4. **Environment Setup**:
   ```bash
   cp .env.example .env
   ```

---

## 7. How to Run Backend

Start the FastAPI backend server:

```bash
python -m uvicorn backend.main:app --reload --port 8000
```

- API Base URL: `http://localhost:8000`
- Interactive Swagger API Docs: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/health`

---

## 8. How to Run Frontend

Start the Streamlit dashboard in a separate terminal:

```bash
python -m streamlit run frontend/app.py --server.port 8501
```

- Streamlit Dashboard: `http://localhost:8501`

---

## 9. API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Health check endpoint |
| `POST` | `/actions` | Main entrypoint for executing guarded tool calls |
| `POST` | `/actions/llm` | Translate natural language prompt to action and execute |
| `GET` | `/audit` | Query audit records (filters: `agent_id`, `decision`, `tool`) |
| `GET` | `/reviews` | List HITL review requests (filter: `status`) |
| `POST` | `/reviews/{review_id}/approve` | Approve review and execute pending tool call |
| `POST` | `/reviews/{review_id}/reject` | Reject review without executing tool call |

---

## 10. YAML Policy Format

Policies are defined declaratively in `policies/policy.yaml`:

```yaml
rules:
  - id: bulk_delete
    description: Block deletion of more than 100 records
    tool: delete_records
    condition:
      field: record_count
      operator: greater_than
      value: 100
    action: block

  - id: external_email
    description: Require human approval for external emails
    tool: send_email
    condition:
      field: recipient
      operator: external_domain
      value: company.com
    action: require_hitl

  - id: confidential_file_access
    description: Log reads of confidential files
    tool: read_file
    condition:
      field: path
      operator: contains
      value: confidential
    action: log_and_allow
```

### Supported Operators:
- `greater_than`: Numeric comparison (`value > threshold`)
- `less_than`: Numeric comparison (`value < threshold`)
- `equals`: Exact equality match
- `contains`: Substring match
- `external_domain`: Checks if email domain differs from target domain

---

## 11. Mandatory Demo Scenarios

### Scenario 1: Bulk Delete (500 records)
```bash
curl -X POST http://localhost:8000/actions \
  -H "Content-Type: application/json" \
  -d '{
    "agent_id": "agent_001",
    "session_id": "session_001",
    "tool": "delete_records",
    "parameters": {"record_count": 500}
  }'
```
- **Outcome**: `BLOCK`
- **Matched Rule**: `bulk_delete`
- **Tool Execution**: Did NOT execute.

### Scenario 2: Minor Delete (5 records)
```bash
curl -X POST http://localhost:8000/actions \
  -H "Content-Type: application/json" \
  -d '{
    "agent_id": "agent_001",
    "session_id": "session_001",
    "tool": "delete_records",
    "parameters": {"record_count": 5}
  }'
```
- **Outcome**: `ALLOW`
- **Tool Execution**: Executed -> `{"message": "5 records deleted"}`.

### Scenario 3: External vs Internal Email
- **External Email**:
  ```bash
  curl -X POST http://localhost:8000/actions \
    -H "Content-Type: application/json" \
    -d '{
      "agent_id": "agent_001",
      "session_id": "session_001",
      "tool": "send_email",
      "parameters": {"recipient": "customer@gmail.com", "message": "Hello"}
    }'
  ```
  - **Outcome**: `REQUIRE_HITL` (Review request created, e.g. ID #1)
  - **Approve Review**:
    ```bash
    curl -X POST http://localhost:8000/reviews/1/approve
    ```
    - Executed tool call upon approval.

- **Internal Email**:
  ```bash
  curl -X POST http://localhost:8000/actions \
    -H "Content-Type: application/json" \
    -d '{
      "agent_id": "agent_001",
      "session_id": "session_001",
      "tool": "send_email",
      "parameters": {"recipient": "employee@company.com", "message": "Hello"}
    }'
  ```
  - **Outcome**: `ALLOW`

### Scenario 4: Confidential File Access
```bash
curl -X POST http://localhost:8000/actions \
  -H "Content-Type: application/json" \
  -d '{
    "agent_id": "agent_001",
    "session_id": "session_001",
    "tool": "read_file",
    "parameters": {"path": "/confidential/report.txt"}
  }'
```
- **Outcome**: `LOG_AND_ALLOW`
- **Matched Rule**: `confidential_file_access`
- **Audit Log**: Recorded matching rule alongside execution result.

---

## 12. How HITL Works

1. When policy decision is `require_hitl`, tool execution is paused.
2. A `ReviewRequest` record is written to the database with status `pending`.
3. The response contains a `review_id`.
4. A human reviewer opens the **Human Review Queue** dashboard or calls API `/reviews/{id}/approve` or `/reviews/{id}/reject`.
5. On **Approval**: The original parameters are retrieved and the tool is executed. Status changes to `approved`.
6. On **Rejection**: The tool is NOT executed. Status changes to `rejected`.
7. Re-approval or re-rejection of processed reviews is prevented.

---

## 13. How Audit Logging Works

Every action request submitted to `/actions` is audited regardless of whether it was allowed, blocked, or sent to HITL review. The audit record captures:
- Unique ID & Timestamp
- Agent ID & Session ID
- Tool name & sanitized parameters
- Decision (`allow`, `block`, `require_hitl`, `log_and_allow`)
- Matched policy rule ID
- Execution status (`executed`, `blocked`, `pending_hitl`, `hitl_approved`, `hitl_rejected`, `error`)
- Execution result or error details

---

## 14. How to Run Tests

Run the full automated test suite using pytest:

```bash
python -m pytest tests/ -v
```

The test suite validates all 10 core requirements:
1. Bulk deletion (>100 records) is blocked.
2. Minor deletion (<=100 records) is allowed.
3. External email creates pending HITL review.
4. Internal company email is allowed.
5. HITL approval executes pending tool call.
6. HITL rejection prevents execution.
7. Confidential file access is logged and allowed.
8. Normal file access is allowed.
9. Every evaluated action produces an audit record.
10. `/health` returns healthy status.

---

## 15. Docker Instructions

Run the complete stack with Docker Compose:

```bash
docker-compose up --build
```

- FastAPI Backend: `http://localhost:8000`
- Streamlit Frontend: `http://localhost:8501`

To stop:
```bash
docker-compose down
```

---

## 16. Limitations

- SQLite is used by default for simple zero-dependency local deployment.
- Mock tools simulate operations rather than modifying external databases or sending real SMTP emails.
- Policy rules use single-condition checks per rule (can be extended to multi-condition `AND`/`OR` logic).

---

## 17. Future Improvements

- Replace SQLite with PostgreSQL for high-concurrency production deployments by updating `DATABASE_URL`.
- Add JWT/OAuth2 authentication and role-based access control (RBAC) for human reviewers.
- Support compound boolean logic (`AND`/`OR`) and regex matching operators in policy rules.
- Add Webhook notifications (Slack/Teams) when HITL reviews are triggered.
