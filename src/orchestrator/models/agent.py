"""Agent Card and response models for A2A protocol."""

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class TaskStatus(str, Enum):
    """A2A Task execution status."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class AgentCard(BaseModel):
    """A2A Agent Card definition - describes an agent's capabilities and endpoint."""

    id: str = Field(..., description="Unique agent identifier")
    name: str = Field(..., description="Human-readable agent name")
    description: str = Field(..., description="Agent description")
    version: str = Field(default="1.0.0", description="Agent version")
    capabilities: list[str] = Field(
        default_factory=list, description="List of capabilities this agent provides"
    )
    endpoint: str = Field(..., description="Agent HTTP endpoint URL")
    input_schema: dict[str, Any] = Field(
        default_factory=dict, description="JSON Schema for input validation"
    )
    output_schema: dict[str, Any] = Field(
        default_factory=dict, description="JSON Schema for output format"
    )
    supported_modalities: list[str] = Field(
        default_factory=lambda: ["text"], description="Supported modalities: text, image, audio"
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Additional agent metadata"
    )


class AgentResponse(BaseModel):
    """Response from an A2A agent."""

    task_id: str = Field(..., description="Task identifier")
    status: TaskStatus = Field(..., description="Task execution status")
    result: dict[str, Any] | None = Field(
        default=None, description="Task result data"
    )
    error: str | None = Field(default=None, description="Error message if failed")
    message: str | None = Field(default=None, description="Human-readable response message")
    artifacts: list[dict[str, Any]] = Field(
        default_factory=list, description="Additional artifacts (files, images, etc.)"
    )
