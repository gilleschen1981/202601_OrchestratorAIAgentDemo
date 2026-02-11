"""Tests for Pydantic models."""

import pytest

from orchestrator.models.intent import IntentDefinition, RecognizedIntent, AlternativeIntent
from orchestrator.models.context import (
    ConversationContext,
    MessageRole,
    UserContext,
    IntentContext,
)
from orchestrator.models.agent import AgentCard, TaskStatus
from orchestrator.models.request import ChatRequest, ChatResponse


class TestIntentModels:
    """Test cases for intent models."""

    def test_intent_definition_creation(self):
        """Test creating an IntentDefinition."""
        intent = IntentDefinition(
            id="test_intent",
            name="test_intent",
            category="test",
            description="A test intent",
            agent_id="test-agent",
            examples=["example 1", "example 2"],
        )

        assert intent.id == "test_intent"
        assert intent.agent_id == "test-agent"
        assert len(intent.examples) == 2

    def test_recognized_intent_with_alternatives(self):
        """Test creating a RecognizedIntent with alternatives."""
        intent = RecognizedIntent(
            intent_id="create_order",
            confidence=0.85,
            reasoning="User wants to create an order",
            extracted_parameters={"product_type": "crown"},
            alternative_intents=[
                AlternativeIntent(intent_id="query_order", confidence=0.15),
            ],
        )

        assert intent.confidence == 0.85
        assert len(intent.alternative_intents) == 1


class TestContextModels:
    """Test cases for context models."""

    def test_conversation_context_add_message(self):
        """Test adding messages to conversation context."""
        context = ConversationContext(
            conversation_id="test-123",
            max_history_length=5,
        )

        context.add_message(MessageRole.USER, "Hello")
        context.add_message(MessageRole.ASSISTANT, "Hi there!")

        assert len(context.history) == 2
        assert context.history[0].role == MessageRole.USER

    def test_conversation_context_truncation(self):
        """Test that history is truncated when exceeding max length."""
        context = ConversationContext(
            conversation_id="test-123",
            max_history_length=3,
        )

        for i in range(5):
            context.add_message(MessageRole.USER, f"Message {i}")

        assert len(context.history) == 3
        assert "Message 2" in context.history[0].content

    def test_get_history_for_llm(self):
        """Test formatting history for LLM input."""
        context = ConversationContext(conversation_id="test-123")
        context.add_message(MessageRole.USER, "Hello")
        context.add_message(MessageRole.ASSISTANT, "Hi!")

        history = context.get_history_for_llm()

        assert len(history) == 2
        assert history[0]["role"] == "user"
        assert history[1]["role"] == "assistant"


class TestAgentModels:
    """Test cases for agent models."""

    def test_agent_card_creation(self):
        """Test creating an AgentCard."""
        card = AgentCard(
            id="test-agent",
            name="Test Agent",
            description="A test agent",
            endpoint="http://localhost:8000/agent",
            capabilities=["test.read", "test.write"],
        )

        assert card.id == "test-agent"
        assert "test.read" in card.capabilities


class TestRequestModels:
    """Test cases for request/response models."""

    def test_chat_request_validation(self):
        """Test ChatRequest validation."""
        request = ChatRequest(
            conversation_id="conv-123",
            message="Hello",
        )

        assert request.conversation_id == "conv-123"
        assert request.patient_id is None

    def test_chat_request_empty_message_fails(self):
        """Test that empty message fails validation."""
        with pytest.raises(ValueError):
            ChatRequest(
                conversation_id="conv-123",
                message="",
            )
