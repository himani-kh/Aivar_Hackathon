from typing import Dict, Any
from backend.schemas import ReadFileParams


def read_file(path: str) -> Dict[str, Any]:
    """Mock file reader tool.

    Returns mock content based on path without opening host files.
    """
    validated = ReadFileParams(path=path)
    clean_path = validated.path

    if "confidential" in clean_path.lower():
        content = "CONFIDENTIAL DATA: Q3 Financial figures, customer SSNs, and executive notes."
    else:
        content = "PUBLIC DATA: General documentation and system guidelines."

    return {
        "path": clean_path,
        "content": content,
        "bytes_read": len(content),
    }
