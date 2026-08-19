from typing import Dict, Any
from backend.schemas import SendEmailParams


def send_email(recipient: str, message: str = "") -> Dict[str, Any]:
    """Mock email sender tool.

    Validates input parameters and returns mock email confirmation.
    """
    validated = SendEmailParams(recipient=recipient, message=message)
    return {
        "message": f"Email sent to {validated.recipient}",
        "recipient": validated.recipient,
        "status": "delivered",
    }
