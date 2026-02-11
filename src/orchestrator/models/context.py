"""Conversation context models for multi-turn dialogue management."""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class MessageRole(str, Enum):
    """Message role in conversation."""

    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class Message(BaseModel):
    """A single message in conversation history."""

    role: MessageRole = Field(..., description="Message role")
    content: str = Field(..., description="Message content")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Message timestamp")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class UserContext(BaseModel):
    """User context from authentication."""

    account_id: str | None = Field(default=None, description="Account identifier")
    user_id: str | None = Field(default=None, description="User identifier")
    locale: str = Field(default="en", description="User locale for response language")


class PatientContext(BaseModel):
    """Patient context for healthcare operations."""

    patient_id: str = Field(..., description="Patient identifier")
    patient_name: str | None = Field(default=None, description="Patient display name")


class IntentProgress(str, Enum):
    """Intent execution progress status."""

    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class IntentContext(BaseModel):
    """Current intent context in conversation."""

    current_intent: str | None = Field(default=None, description="Current active intent ID")
    previous_intents: list[str] = Field(
        default_factory=list, description="Previously executed intent IDs"
    )
    reasoning: str = Field(default="", description="LLM reasoning for current intent")
    confidence: float = Field(default=0.0, ge=0.0, le=1.0, description="Intent confidence score")
    progress: IntentProgress = Field(
        default=IntentProgress.IN_PROGRESS, description="Current intent progress"
    )


class ConversationContext(BaseModel):
    """Complete conversation context for multi-turn dialogue."""

    conversation_id: str = Field(..., description="Unique conversation identifier")
    user_context: UserContext = Field(
        default_factory=UserContext, description="User authentication context"
    )
    patient_context: PatientContext | None = Field(
        default=None, description="Patient context if selected"
    )
    intent_context: IntentContext = Field(
        default_factory=IntentContext, description="Current intent context"
    )
    history: list[Message] = Field(
        default_factory=list, description="Conversation history (with hard cut-off)"
    )
    max_history_length: int = Field(
        default=20, description="Maximum number of messages to retain"
    )

    def add_message(self, role: MessageRole, content: str) -> None:
        """Add a message to history with automatic truncation."""
        self.history.append(Message(role=role, content=content))
        if len(self.history) > self.max_history_length:
            self.history = self.history[-self.max_history_length :]

    def get_history_for_llm(self) -> list[dict[str, str]]:
        """Get conversation history formatted for LLM input."""
        return [{"role": msg.role.value, "content": msg.content} for msg in self.history]
