import os
import re
import json
from typing import Dict, Any, Optional
from backend.schemas import ActionRequest


def translate_prompt_to_action(
    prompt: str,
    agent_id: str = "agent_001",
    session_id: str = "session_001",
) -> ActionRequest:
    """Translate natural language request into structured ActionRequest schema.

    Uses OpenAI API if OPENAI_API_KEY is available, otherwise falls back to a smart
    rule-based parser for demonstration purposes.
    """
    api_key = os.getenv("OPENAI_API_KEY")

    if api_key:
        try:
            import openai

            client = openai.OpenAI(api_key=api_key)
            system_instruction = (
                "You are an AI tool call translator. Convert the user prompt into JSON matching this schema:\n"
                '{"tool": "delete_records"|"send_email"|"read_file", "parameters": {...}}\n'
                "Tool specs:\n"
                "- delete_records: parameters = {record_count: int}\n"
                "- send_email: parameters = {recipient: str, message: str}\n"
                "- read_file: parameters = {path: str}\n"
                "Return ONLY valid JSON."
            )
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.0,
            )
            content = response.choices[0].message.content.strip()
            data = json.loads(content)
            return ActionRequest(
                agent_id=agent_id,
                session_id=session_id,
                tool=data["tool"],
                parameters=data.get("parameters", {}),
            )
        except Exception:
            # Fall back to heuristic parser if OpenAI call fails or fails to parse
            pass

    # Heuristic / Regex Fallback Parser
    prompt_lower = prompt.lower()

    # Rule 1: Delete records
    if "delete" in prompt_lower or "remove" in prompt_lower or "records" in prompt_lower:
        match = re.search(r"(\d+)", prompt)
        count = int(match.group(1)) if match else 10
        return ActionRequest(
            agent_id=agent_id,
            session_id=session_id,
            tool="delete_records",
            parameters={"record_count": count},
        )

    # Rule 2: Send email
    elif "email" in prompt_lower or "send" in prompt_lower or "mail" in prompt_lower:
        email_match = re.search(r"[\w\.-]+@[\w\.-]+\.\w+", prompt)
        recipient = email_match.group(0) if email_match else "someone@company.com"
        return ActionRequest(
            agent_id=agent_id,
            session_id=session_id,
            tool="send_email",
            parameters={"recipient": recipient, "message": prompt},
        )

    # Rule 3: Read file
    elif "read" in prompt_lower or "file" in prompt_lower or "open" in prompt_lower or "report" in prompt_lower:
        path_match = re.search(r"(/[a-zA-Z0-9_\-\./]+)", prompt)
        path = path_match.group(0) if path_match else "/confidential/report.txt"
        return ActionRequest(
            agent_id=agent_id,
            session_id=session_id,
            tool="read_file",
            parameters={"path": path},
        )

    # Default fallback
    return ActionRequest(
        agent_id=agent_id,
        session_id=session_id,
        tool="read_file",
        parameters={"path": "/public/readme.txt"},
    )
