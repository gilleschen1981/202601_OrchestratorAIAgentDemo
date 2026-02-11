"""A2A Protocol data models."""

from typing import Any

from pydantic import BaseModel, Field


class Task(BaseModel):
    """A2A Task - represents a work request to an agent."""

    task_id: str = Field(..., description="Unique task identifier")
    intent: str = Field(..., description="Intent identifier")
    input: dict[str, Any] = Field(default_factory=dict, description="Task input parameters")
    context: dict[str, Any] = Field(
        default_factory=dict, description="Conversation and user context"
    )


class TaskResult(BaseModel):
    """A2A Task Result - response from an agent."""

    task_id: str = Field(..., description="Task identifier")
    status: str = Field(..., description="Task status: completed, failed, pending")
    result: dict[str, Any] | None = Field(default=None, description="Task result data")
    error: str | None = Field(default=None, description="Error message if failed")
    message: str | None = Field(default=None, description="Human-readable message")
