"""A2A protocol endpoint for DSCore Assistant Agent."""
from fastapi import APIRouter, Depends
from agents.base import A2ATask, A2ATaskResult
from agents.dscore_assistant.llm import AssistantLLMProvider
from agents.dscore_assistant.api.dependencies import get_llm_provider
import logging

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/agent/assistant", response_model=A2ATaskResult)
async def handle_task(
    task: A2ATask, llm_provider: AssistantLLMProvider = Depends(get_llm_provider)
) -> A2ATaskResult:
    """
    Handle A2A task for assistant agent.

    This agent serves as a fallback for unknown intents and general assistance.

    Args:
        task: A2A task from orchestrator
        llm_provider: LLM provider instance

    Returns:
        Task execution result with conversational response
    """
    try:
        logger.info(f"Handling task {task.task_id} with intent {task.intent}")

        # Extract message and context
        user_message = task.input.get("message", "")
        context = task.context or {}

        # Extract conversation history if available
        conversation_history = context.get("conversation_history")

        # Generate response
        response_text = await llm_provider.generate_response(
            user_message=user_message,
            conversation_history=conversation_history,
            context=context,
        )

        return A2ATaskResult(
            task_id=task.task_id,
            status="completed",
            result={"response": response_text, "message": response_text},
            message="Response generated successfully",
        )

    except Exception as e:
        logger.error(f"Error handling task {task.task_id}: {e}", exc_info=True)
        return A2ATaskResult(
            task_id=task.task_id,
            status="failed",
            error=str(e),
            message=f"Failed to generate response: {str(e)}",
        )
