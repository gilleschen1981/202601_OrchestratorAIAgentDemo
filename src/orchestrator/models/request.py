"""API request and response models."""

from typing import Any

from pydantic import BaseModel, Field

from orchestrator.models.agent import AgentResponse
from orchestrator.models.intent import RecognizedIntent


class ChatRequest(BaseModel):
    """Chat API request model."""

    conversation_id: str = Field(..., description="Unique conversation identifier")
    message: str = Field(..., min_length=1, description="User message")
    patient_id: str | None = Field(default=None, description="Optional patient context")


class IntentSummary(BaseModel):
    """Summary of an intent for listing endpoints."""

    id: str = Field(..., description="Intent identifier")
    name: str = Field(..., description="Intent name")
    category: str = Field(..., description="Intent category")
    description: str = Field(..., description="Brief description")
    agent_id: str = Field(..., description="Associated agent ID")


class ChatResponse(BaseModel):
    """Chat API response model."""

    conversation_id: str = Field(..., description="Conversation identifier")
    intent: RecognizedIntent | None = Field(
        default=None, description="Recognized intent details"
    )
    response: AgentResponse | None = Field(
        default=None, description="Agent response"
    )
    message: str = Field(default="", description="Response message to user")
    suggestions: list[str] | None = Field(
        default=None, description="Suggested follow-up actions"
    )
    needs_confirmation: bool = Field(
        default=False, description="Whether user confirmation is needed for intent"
    )
    alternative_intents: list[IntentSummary] | None = Field(
        default=None, description="Alternative intents when confidence is low"
    )


class StreamEvent(BaseModel):
    """SSE stream event model."""

    event: str = Field(..., description="Event type: intent, response, done, error")
    data: dict[str, Any] = Field(default_factory=dict, description="Event payload")
