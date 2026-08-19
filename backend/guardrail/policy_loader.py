import os
from typing import List, Dict, Any, Optional
import yaml
from pydantic import BaseModel


class PolicyCondition(BaseModel):
    field: str
    operator: str
    value: Any


class PolicyRule(BaseModel):
    id: str
    description: str
    tool: str
    condition: PolicyCondition
    action: str  # allow, block, require_hitl, log_and_allow


class PolicyConfig(BaseModel):
    rules: List[PolicyRule] = []


def load_policies(policy_path: Optional[str] = None) -> PolicyConfig:
    """Load policy definitions from YAML configuration file."""
    if policy_path is None:
        policy_path = os.getenv("POLICY_PATH", "policies/policy.yaml")

    if not os.path.isabs(policy_path):
        # Resolve relative to project root (up 2 levels from this file or cwd)
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        resolved_path = os.path.join(base_dir, policy_path)
        if os.path.exists(resolved_path):
            policy_path = resolved_path

    if not os.path.exists(policy_path):
        # Return empty policy config if file doesn't exist
        return PolicyConfig(rules=[])

    with open(policy_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}

    return PolicyConfig(**data)
