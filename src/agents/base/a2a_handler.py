"""A2A protocol handler for agents."""
from pydantic import BaseModel
from typing import Dict, Any, Optional


class A2ATask(BaseModel):
    """A2A Task model."""

    task_id: str
    intent: str
    input: Dict[str, Any]
    context: Optional[Dict[str, Any]] = None


class A2ATaskResult(BaseModel):
    """A2A Task Result model."""

    task_id: str
    status: str  # completed, failed, in_progress
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    message: Optional[str] = None
