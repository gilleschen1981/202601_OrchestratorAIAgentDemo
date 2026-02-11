"""Context Manager - manages conversation context for multi-turn dialogue."""

import logging
from typing import Dict

from orchestrator.models.context import (
    ConversationContext,
    IntentContext,
    IntentProgress,
    MessageRole,
    PatientContext,
    UserContext,
)

logger = logging.getLogger(__name__)


class ContextManager:
    """Manages conversation contexts for multi-turn dialogues.

    Stores contexts in memory. For production, consider using Redis or similar.
    """

    def __init__(self, max_history_length: int = 20):
        """Initialize the context manager.

        Args:
            max_history_length: Maximum messages to retain per conversation.
        """
        self._contexts: Dict[str, ConversationContext] = {}
        self._max_history_length = max_history_length

    def get_or_create(
        self,
        conversation_id: str,
        user_context: UserContext | None = None,
        patient_context: PatientContext | None = None,
    ) -> ConversationContext:
        """Get existing context or create a new one.

        Args:
            conversation_id: Unique conversation identifier.
            user_context: Optional user context to set.
            patient_context: Optional patient context to set.

        Returns:
            ConversationContext instance.
        """
        if conversation_id not in self._contexts:
            logger.info(f"Creating new context for conversation: {conversation_id}")
            self._contexts[conversation_id] = ConversationContext(
                conversation_id=conversation_id,
                user_context=user_context or UserContext(),
                patient_context=patient_context,
                max_history_length=self._max_history_length,
            )
        else:
            # Update contexts if provided
            ctx = self._contexts[conversation_id]
            if user_context:
                ctx.user_context = user_context
            if patient_context:
                ctx.patient_context = patient_context

        return self._contexts[conversation_id]

    def get(self, conversation_id: str) -> ConversationContext | None:
        """Get an existing context.

        Args:
            conversation_id: Conversation identifier.

        Returns:
            ConversationContext or None if not found.
        """
        return self._contexts.get(conversation_id)

    def add_user_message(self, conversation_id: str, message: str) -> None:
        """Add a user message to conversation history.

        Args:
            conversation_id: Conversation identifier.
            message: User message content.
        """
        ctx = self.get(conversation_id)
        if ctx:
            ctx.add_message(MessageRole.USER, message)

    def add_assistant_message(self, conversation_id: str, message: str) -> None:
        """Add an assistant message to conversation history.

        Args:
            conversation_id: Conversation identifier.
            message: Assistant message content.
        """
        ctx = self.get(conversation_id)
        if ctx:
            ctx.add_message(MessageRole.ASSISTANT, message)

    def update_intent_context(
        self,
        conversation_id: str,
        intent_id: str,
        confidence: float,
        reasoning: str,
        progress: IntentProgress = IntentProgress.IN_PROGRESS,
    ) -> None:
        """Update the intent context for a conversation.

        Args:
            conversation_id: Conversation identifier.
            intent_id: Current intent ID.
            confidence: Intent confidence score.
            reasoning: LLM reasoning for the intent.
            progress: Intent execution progress.
        """
        ctx = self.get(conversation_id)
        if not ctx:
            return

        # Track intent switch
        if ctx.intent_context.current_intent and ctx.intent_context.current_intent != intent_id:
            ctx.intent_context.previous_intents.append(ctx.intent_context.current_intent)
            logger.info(
                f"Intent switch detected: {ctx.intent_context.current_intent} -> {intent_id}"
            )

        ctx.intent_context = IntentContext(
            current_intent=intent_id,
            previous_intents=ctx.intent_context.previous_intents,
            reasoning=reasoning,
            confidence=confidence,
            progress=progress,
        )

    def set_patient_context(
        self,
        conversation_id: str,
        patient_id: str,
        patient_name: str | None = None,
    ) -> None:
        """Set patient context for a conversation.

        Args:
            conversation_id: Conversation identifier.
            patient_id: Patient identifier.
            patient_name: Optional patient name.
        """
        ctx = self.get(conversation_id)
        if ctx:
            ctx.patient_context = PatientContext(
                patient_id=patient_id,
                patient_name=patient_name,
            )

    def clear(self, conversation_id: str) -> None:
        """Clear a conversation context.

        Args:
            conversation_id: Conversation identifier.
        """
        if conversation_id in self._contexts:
            del self._contexts[conversation_id]
            logger.info(f"Cleared context for conversation: {conversation_id}")

    def clear_all(self) -> None:
        """Clear all conversation contexts."""
        self._contexts.clear()
        logger.info("Cleared all conversation contexts")
