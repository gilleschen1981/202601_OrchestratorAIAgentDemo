"""Tests for DSCore Assistant Agent."""
import pytest
from unittest.mock import AsyncMock, patch
from agents.base import A2ATask, A2ATaskResult
from agents.dscore_assistant.llm import AssistantLLMProvider


@pytest.fixture
def sample_task():
    """Sample A2A task for testing."""
    return A2ATask(
        task_id="test-123",
        intent="unknown_intent",
        input={"message": "Hello, what is DSCore?"},
        context={
            "conversation_history": [],
            "user_info": {"user_id": "test-user"},
        },
    )


@pytest.fixture
def mock_llm_provider():
    """Mock LLM provider."""
    with patch("agents.dscore_assistant.llm.provider.google.auth.default") as mock_auth:
        mock_auth.return_value = (None, "test-project")
        provider = AssistantLLMProvider(
            model_name="gemini-2.0-flash-exp",
            temperature=0.7,
            system_prompt="You are a test assistant.",
        )
        return provider


@pytest.mark.asyncio
async def test_generate_response(mock_llm_provider):
    """Test basic response generation."""
    # Mock the chat model
    with patch.object(mock_llm_provider, "_get_chat_model") as mock_get_model:
        mock_model = AsyncMock()
        mock_response = AsyncMock()
        mock_response.content = "DSCore is a dental platform."
        mock_model.ainvoke = AsyncMock(return_value=mock_response)
        mock_get_model.return_value = mock_model

        response = await mock_llm_provider.generate_response(
            user_message="What is DSCore?",
            conversation_history=None,
            context=None,
        )

        assert response == "DSCore is a dental platform."
        mock_model.ainvoke.assert_called_once()


@pytest.mark.asyncio
async def test_generate_fallback_response(mock_llm_provider):
    """Test fallback response generation."""
    with patch.object(mock_llm_provider, "_get_chat_model") as mock_get_model:
        mock_model = AsyncMock()
        mock_response = AsyncMock()
        mock_response.content = "I'm not sure I understand. Can you rephrase?"
        mock_model.ainvoke = AsyncMock(return_value=mock_response)
        mock_get_model.return_value = mock_model

        response = await mock_llm_provider.generate_fallback_response(
            user_message="blah blah", recognized_intent=None, confidence=None
        )

        assert "rephrase" in response.lower() or "understand" in response.lower()


@pytest.mark.asyncio
async def test_a2a_handler_unknown_intent(sample_task):
    """Test A2A handler with unknown intent."""
    from agents.dscore_assistant.api.routes.a2a import handle_task
    from agents.dscore_assistant.llm import AssistantLLMProvider

    # Mock the LLM provider
    mock_provider = AsyncMock(spec=AssistantLLMProvider)
    mock_provider.generate_fallback_response = AsyncMock(
        return_value="I can help you with DSCore. What would you like to know?"
    )

    result = await handle_task(task=sample_task, llm_provider=mock_provider)

    assert isinstance(result, A2ATaskResult)
    assert result.task_id == "test-123"
    assert result.status == "completed"
    assert "response" in result.result
    mock_provider.generate_fallback_response.assert_called_once()


@pytest.mark.asyncio
async def test_a2a_handler_general_assistance():
    """Test A2A handler with general assistance intent."""
    from agents.dscore_assistant.api.routes.a2a import handle_task
    from agents.dscore_assistant.llm import AssistantLLMProvider

    task = A2ATask(
        task_id="test-456",
        intent="general_help",
        input={"message": "How do I create an order?"},
        context={},
    )

    mock_provider = AsyncMock(spec=AssistantLLMProvider)
    mock_provider.generate_response = AsyncMock(
        return_value="To create an order, you need to..."
    )

    result = await handle_task(task=task, llm_provider=mock_provider)

    assert result.status == "completed"
    assert "order" in result.result["response"].lower()
    mock_provider.generate_response.assert_called_once()


@pytest.mark.asyncio
async def test_response_with_conversation_history(mock_llm_provider):
    """Test response generation with conversation history."""
    conversation_history = [
        {"role": "user", "content": "What is DSCore?"},
        {"role": "assistant", "content": "DSCore is a dental platform."},
        {"role": "user", "content": "What features does it have?"},
    ]

    with patch.object(mock_llm_provider, "_get_chat_model") as mock_get_model:
        mock_model = AsyncMock()
        mock_response = AsyncMock()
        mock_response.content = "DSCore has order management, patient tracking, etc."
        mock_model.ainvoke = AsyncMock(return_value=mock_response)
        mock_get_model.return_value = mock_model

        response = await mock_llm_provider.generate_response(
            user_message="Tell me more",
            conversation_history=conversation_history,
            context=None,
        )

        assert "order" in response.lower() or "patient" in response.lower()
        # Verify that conversation history was included
        call_args = mock_model.ainvoke.call_args[0][0]
        assert len(call_args) > 1  # Should have system + history + current message


@pytest.mark.asyncio
async def test_error_handling(mock_llm_provider):
    """Test error handling in LLM provider."""
    with patch.object(mock_llm_provider, "_get_chat_model") as mock_get_model:
        mock_model = AsyncMock()
        mock_model.ainvoke = AsyncMock(side_effect=Exception("API Error"))
        mock_get_model.return_value = mock_model

        with pytest.raises(Exception) as exc_info:
            await mock_llm_provider.generate_response(
                user_message="Test", conversation_history=None, context=None
            )

        assert "API Error" in str(exc_info.value)


@pytest.mark.asyncio
async def test_fallback_error_handling(mock_llm_provider):
    """Test error handling in fallback response."""
    with patch.object(mock_llm_provider, "_get_chat_model") as mock_get_model:
        mock_model = AsyncMock()
        mock_model.ainvoke = AsyncMock(side_effect=Exception("LLM Failure"))
        mock_get_model.return_value = mock_model

        # Should return a static fallback message
        response = await mock_llm_provider.generate_fallback_response(
            user_message="Test", recognized_intent=None, confidence=None
        )

        # Should still return something helpful
        assert len(response) > 0
        assert "sorry" in response.lower() or "error" in response.lower() or "help" in response.lower()
