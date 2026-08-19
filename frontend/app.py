import os
import requests
import streamlit as st
import pandas as pd

# Page config
st.set_page_config(
    page_title="Action Guardrail for AI Agents",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

# Custom CSS for modern dark UI aesthetics
st.markdown(
    """
    <style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        background: linear-gradient(90deg, #4F46E5 0%, #06B6D4 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        font-size: 1.05rem;
        color: #9CA3AF;
        margin-bottom: 1.5rem;
    }
    .badge-allow {
        background-color: #065F46;
        color: #34D399;
        padding: 0.4rem 0.8rem;
        border-radius: 6px;
        font-weight: 700;
        font-size: 1.1rem;
        display: inline-block;
    }
    .badge-block {
        background-color: #991B1B;
        color: #FCA5A5;
        padding: 0.4rem 0.8rem;
        border-radius: 6px;
        font-weight: 700;
        font-size: 1.1rem;
        display: inline-block;
    }
    .badge-hitl {
        background-color: #92400E;
        color: #FCD34D;
        padding: 0.4rem 0.8rem;
        border-radius: 6px;
        font-weight: 700;
        font-size: 1.1rem;
        display: inline-block;
    }
    .badge-log-allow {
        background-color: #1E40AF;
        color: #93C5FD;
        padding: 0.4rem 0.8rem;
        border-radius: 6px;
        font-weight: 700;
        font-size: 1.1rem;
        display: inline-block;
    }
    .hitl-card {
        background-color: #F8FAFC;
        border: 1px solid #CBD5E1;
        border-radius: 12px;
        padding: 1.25rem;
        margin-bottom: 1rem;
        color: #1E293B;
        box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.05);
    }
    .hitl-card h4 {
        color: #0F172A;
        font-size: 1.15rem;
        font-weight: 700;
        margin-top: 0;
        margin-bottom: 0.75rem;
        border-bottom: 1px solid #E2E8F0;
        padding-bottom: 0.5rem;
    }
    .hitl-card p {
        color: #1E293B;
        font-size: 0.95rem;
        margin-top: 0;
        margin-bottom: 0.5rem;
        line-height: 1.5;
    }
    .hitl-card b {
        color: #0F172A;
        font-weight: 600;
    }
    .hitl-card code {
        background-color: #E2E8F0;
        color: #0F172A;
        padding: 0.2rem 0.5rem;
        border-radius: 4px;
        font-size: 0.88rem;
        font-family: monospace;
        border: 1px solid #CBD5E1;
    }
    .hitl-card small {
        color: #475569;
        font-size: 0.85rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Header
st.markdown('<div class="main-header">🛡️ Action Guardrail for AI Agents</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-header">Pre-execution governance layer intercepting and evaluating AI tool calls against YAML policies.</div>',
    unsafe_allow_html=True,
)

# Check backend connection
backend_online = False
try:
    health_resp = requests.get(f"{BACKEND_URL}/health", timeout=2)
    if health_resp.status_code == 200:
        backend_online = True
except Exception:
        backend_online = False

if not backend_online:
    st.error(f"⚠️ Cannot connect to backend server at `{BACKEND_URL}`. Please start FastAPI (`uvicorn backend.main:app --port 8000`).")

# Navigation tabs
tab1, tab2, tab3 = st.tabs(["🚀 Action Simulator", "👥 Human Review Queue", "📋 Audit Logs"])

# ==========================================
# TAB 1: ACTION SIMULATOR
# ==========================================
with tab1:
    st.subheader("Simulate AI Agent Tool Call")
    st.write("Proposed tool calls pass through the policy engine before execution.")

    # Mandatory Presets Section
    st.markdown("#### ⚡ Quick Demo Presets (Mandatory Test Scenarios)")
    col_p1, col_p2, col_p3, col_p4, col_p5 = st.columns(5)

    preset_triggered = None
    if col_p1.button("🔴 Bulk Delete (500)", help="Should BLOCK execution"):
        preset_triggered = {
            "tool": "delete_records",
            "params": {"record_count": 500},
        }
    if col_p2.button("🟢 Minor Delete (5)", help="Should ALLOW execution"):
        preset_triggered = {
            "tool": "delete_records",
            "params": {"record_count": 5},
        }
    if col_p3.button("🟠 External Email", help="Should REQUIRE HITL approval"):
        preset_triggered = {
            "tool": "send_email",
            "params": {"recipient": "customer@gmail.com", "message": "Hello Customer"},
        }
    if col_p4.button("🟢 Internal Email", help="Should ALLOW execution"):
        preset_triggered = {
            "tool": "send_email",
            "params": {"recipient": "employee@company.com", "message": "Internal memo"},
        }
    if col_p5.button("🔵 Confidential File", help="Should LOG AND ALLOW"):
        preset_triggered = {
            "tool": "read_file",
            "params": {"path": "/confidential/report.txt"},
        }

    st.divider()

    col_left, col_right = st.columns([1, 1])

    with col_left:
        st.markdown("#### Input Action Details")

        agent_id = st.text_input("Agent ID", value="agent_001")
        session_id = st.text_input("Session ID", value="session_001")

        # Determine tool selection based on preset if clicked
        default_tool = "delete_records"
        if preset_triggered:
            default_tool = preset_triggered["tool"]

        tool = st.selectbox(
            "Select Tool",
            ["delete_records", "send_email", "read_file"],
            index=["delete_records", "send_email", "read_file"].index(default_tool),
        )

        parameters = {}
        if tool == "delete_records":
            default_count = preset_triggered["params"]["record_count"] if (preset_triggered and preset_triggered["tool"] == "delete_records") else 500
            record_count = st.number_input("Record Count", min_value=1, max_value=10000, value=default_count)
            parameters = {"record_count": record_count}

        elif tool == "send_email":
            default_recipient = preset_triggered["params"]["recipient"] if (preset_triggered and preset_triggered["tool"] == "send_email") else "someone@gmail.com"
            default_message = preset_triggered["params"]["message"] if (preset_triggered and preset_triggered["tool"] == "send_email") else "Hello"
            recipient = st.text_input("Recipient Email", value=default_recipient)
            message = st.text_area("Message Content", value=default_message)
            parameters = {"recipient": recipient, "message": message}

        elif tool == "read_file":
            default_path = preset_triggered["params"]["path"] if (preset_triggered and preset_triggered["tool"] == "read_file") else "/confidential/report.txt"
            path = st.text_input("File Path", value=default_path)
            parameters = {"path": path}

        submit_btn = st.button("🛡️ Execute Guarded Action", type="primary")

    with col_right:
        st.markdown("#### Guardrail Evaluation Result")

        if submit_btn or preset_triggered:
            if not backend_online:
                st.error("Backend is offline.")
            else:
                payload = {
                    "agent_id": agent_id,
                    "session_id": session_id,
                    "tool": tool,
                    "parameters": parameters,
                }
                with st.spinner("Evaluating against policy engine..."):
                    res = requests.post(f"{BACKEND_URL}/actions", json=payload)

                if res.status_code == 200:
                    data = res.json()
                    decision = data.get("decision", "unknown")

                    st.markdown("---")
                    # Badge display
                    if decision == "allow":
                        st.markdown('<div class="badge-allow">✅ ALLOWED</div>', unsafe_allow_html=True)
                    elif decision == "block":
                        st.markdown('<div class="badge-block">🚫 BLOCKED</div>', unsafe_allow_html=True)
                    elif decision == "require_hitl":
                        st.markdown('<div class="badge-hitl">⏳ PENDING HUMAN REVIEW (HITL)</div>', unsafe_allow_html=True)
                    elif decision == "log_and_allow":
                        st.markdown('<div class="badge-log-allow">📝 LOGGED AND ALLOWED</div>', unsafe_allow_html=True)

                    st.markdown(f"**Matched Rule:** `{data.get('matched_rule') or 'None (Default Allow)'}`")
                    st.markdown(f"**Governance Reason:** {data.get('reason') or 'None'}")
                    st.markdown(f"**Execution Status:** `{data.get('execution_status')}`")

                    if data.get("review_id"):
                        st.info(f"💡 Created Review Request ID #{data['review_id']}. Navigate to 'Human Review Queue' tab to approve or reject.")

                    st.markdown("##### Execution Result / Output")
                    if data.get("result"):
                        st.json(data["result"])
                    elif data.get("error"):
                        st.error(data["error"])
                    else:
                        st.write("*No output (Execution was blocked or queued for human review).*")

                else:
                    st.error(f"API Error ({res.status_code}): {res.text}")


# ==========================================
# TAB 2: HUMAN REVIEW QUEUE
# ==========================================
with tab2:
    st.subheader("Human-in-the-Loop (HITL) Review Queue")
    st.write("Actions requiring human approval are held here. Approving triggers execution of the original tool call.")

    col_filter, col_refresh = st.columns([3, 1])
    with col_filter:
        status_filter = st.selectbox("Filter Status", ["pending", "approved", "rejected", "All"], index=0)
    with col_refresh:
        st.write("")
        st.write("")
        refresh_reviews = st.button("🔄 Refresh Queue")

    if backend_online:
        url = f"{BACKEND_URL}/reviews"
        if status_filter != "All":
            url += f"?status={status_filter}"

        reviews_res = requests.get(url)
        if reviews_res.status_code == 200:
            reviews = reviews_res.json()

            if not reviews:
                st.info(f"No review requests found matching status '{status_filter}'.")
            else:
                for rev in reviews:
                    rev_id = rev["id"]
                    rev_status = rev["status"]

                    with st.container():
                        st.markdown(
                            f"""
                            <div class="hitl-card">
                                <h4>Review Request #{rev_id} &nbsp;—&nbsp; Tool: <code>{rev['tool']}</code></h4>
                                <p><b>Status:</b> <code>{rev_status.upper()}</code> &nbsp;|&nbsp; <b>Agent:</b> <code>{rev['agent_id']}</code> &nbsp;|&nbsp; <b>Session:</b> <code>{rev['session_id']}</code></p>
                                <p><b>Matched Rule:</b> <code>{rev['matched_rule']}</code></p>
                                <p><b>Reason:</b> {rev['reason']}</p>
                                <p><b>Parameters:</b><br><code style="display:inline-block; margin-top:4px; padding:6px 10px; white-space:pre-wrap;">{rev['parameters']}</code></p>
                                <p><small>Created at: {rev['created_at']}</small></p>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

                        if rev_status == "pending":
                            col_app, col_rej, _ = st.columns([1, 1, 4])

                            if col_app.button(f"✅ Approve #{rev_id}", key=f"app_{rev_id}", type="primary"):
                                app_res = requests.post(f"{BACKEND_URL}/reviews/{rev_id}/approve")
                                if app_res.status_code == 200:
                                    st.success(f"Review #{rev_id} Approved & Executed!")
                                    st.rerun()
                                else:
                                    st.error(f"Error approving: {app_res.text}")

                            if col_rej.button(f"❌ Reject #{rev_id}", key=f"rej_{rev_id}"):
                                rej_res = requests.post(f"{BACKEND_URL}/reviews/{rev_id}/reject")
                                if rej_res.status_code == 200:
                                    st.warning(f"Review #{rev_id} Rejected (Tool Execution Cancelled).")
                                    st.rerun()
                                else:
                                    st.error(f"Error rejecting: {rej_res.text}")

                        st.markdown("---")
        else:
            st.error("Failed to load review requests.")


# ==========================================
# TAB 3: AUDIT LOGS
# ==========================================
with tab3:
    st.subheader("Audit Logs")
    st.write("Immutable record of every evaluated action, policy decision, and tool execution result.")

    if backend_online:
        col_f1, col_f2, col_f3, col_f4 = st.columns(4)
        with col_f1:
            f_agent = st.text_input("Filter Agent ID", value="")
        with col_f2:
            f_decision = st.selectbox("Filter Decision", ["All", "allow", "block", "require_hitl", "log_and_allow"])
        with col_f3:
            f_tool = st.selectbox("Filter Tool", ["All", "delete_records", "send_email", "read_file"])
        with col_f4:
            st.write("")
            st.write("")
            refresh_audit = st.button("🔄 Fetch Logs")

        query_params = []
        if f_agent:
            query_params.append(f"agent_id={f_agent}")
        if f_decision != "All":
            query_params.append(f"decision={f_decision}")
        if f_tool != "All":
            query_params.append(f"tool={f_tool}")

        audit_url = f"{BACKEND_URL}/audit"
        if query_params:
            audit_url += "?" + "&".join(query_params)

        audit_res = requests.get(audit_url)
        if audit_res.status_code == 200:
            logs = audit_res.json()
            if not logs:
                st.info("No audit logs found.")
            else:
                df = pd.DataFrame(logs)
                # Reorder columns for display
                cols_order = [
                    "id",
                    "timestamp",
                    "agent_id",
                    "tool",
                    "decision",
                    "execution_status",
                    "matched_rule",
                    "parameters",
                    "execution_result",
                    "error",
                ]
                df = df[[c for c in cols_order if c in df.columns]]
                st.dataframe(df, use_container_width=True)
        else:
            st.error("Failed to load audit logs.")
