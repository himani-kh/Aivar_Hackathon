from typing import Dict, Callable, Any, Type
from pydantic import BaseModel
from backend.tools.delete_tool import delete_records
from backend.tools.email_tool import send_email
from backend.tools.file_tool import read_file
from backend.schemas import DeleteRecordsParams, SendEmailParams, ReadFileParams

TOOL_REGISTRY: Dict[str, Callable[..., Any]] = {
    "delete_records": delete_records,
    "send_email": send_email,
    "read_file": read_file,
}

TOOL_SCHEMA_REGISTRY: Dict[str, Type[BaseModel]] = {
    "delete_records": DeleteRecordsParams,
    "send_email": SendEmailParams,
    "read_file": ReadFileParams,
}


def get_tool_function(tool_name: str) -> Callable[..., Any]:
    """Retrieve execution function for given tool name."""
    if tool_name not in TOOL_REGISTRY:
        raise ValueError(f"Unknown tool: '{tool_name}'")
    return TOOL_REGISTRY[tool_name]


def validate_tool_params(tool_name: str, params: Dict[str, Any]) -> Dict[str, Any]:
    """Validate tool parameters against registered Pydantic schema."""
    if tool_name not in TOOL_SCHEMA_REGISTRY:
        raise ValueError(f"Unknown tool: '{tool_name}'")
    schema_cls = TOOL_SCHEMA_REGISTRY[tool_name]
    validated_model = schema_cls(**params)
    return validated_model.model_dump()
