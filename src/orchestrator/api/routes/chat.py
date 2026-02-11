"""Chat endpoints - main conversation API."""

import uuid
import logging

from fastapi import APIRouter, Depends

from orchestrator.a2a.client import A2AClient
from orchestrator.a2a.models import Task
from orchestrator.api.dependencies import (
    get_a2a_client,
    get_agent_registry,
    get_context_manager,
    get_intent_engine,
)
from orchestrator.core.context_manager import ContextManager
from orchestrator.core.intent_engine import IntentEngine
from orchestrator.models.agent import AgentResponse, TaskStatus
from orchestrator.models.context import IntentProgress, PatientContext
from orchestrator.models.request import ChatRequest, ChatResponse
from orchestrator.registry.agent_registry import AgentRegistry

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["Chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    intent_engine: IntentEngine = Depends(get_intent_engine),
    context_manager: ContextManager = Depends(get_context_manager),
    agent_registry: AgentRegistry = Depends(get_agent_registry),
    a2a_client: A2AClient = Depends(get_a2a_client),
) -> ChatResponse:
    """Main chat endpoint for intent recognition and agent dispatch.

    Flow:
    1. Get or create conversation context
    2. Recognize intent from user message
    3. Dispatch to appropriate agent via A2A protocol
    4. Return response
    """
    try:
        logger.info("=" * 60)
        logger.info(f"[Chat] Received message: {request.message}")
        logger.info(f"[Chat] Conversation ID: {request.conversation_id}")

        # Get or create conversation context
        patient_context = None
        if request.patient_id:
            patient_context = PatientContext(patient_id=request.patient_id)

        context = context_manager.get_or_create(
            conversation_id=request.conversation_id,
            patient_context=patient_context,
        )

        # Add user message to history
        context_manager.add_user_message(request.conversation_id, request.message)

        # Recognize intent
        recognized = await intent_engine.recognize(
            user_message=request.message,
            context=context,
        )
        logger.info(f"[Chat] Intent recognized: {recognized.intent_id} (confidence: {recognized.confidence:.2f})")
        logger.info(f"[Chat] Reasoning: {recognized.reasoning}")

        # Update intent context
        context_manager.update_intent_context(
            conversation_id=request.conversation_id,
            intent_id=recognized.intent_id,
            confidence=recognized.confidence,
            reasoning=recognized.reasoning,
        )

        # Check if intent is unknown - use fallback assistant agent
        if recognized.intent_id == "unknown_intent":
            # Override agent_id to use DScore Assistant as fallback
            recognized.agent_id = "dscore-assistant-agent"

        # Dispatch to agent via A2A protocol
        logger.info(f"[Chat] Dispatching to agent: {recognized.agent_id}")
        agent_response = await _dispatch_to_agent(
            recognized, request, agent_registry, a2a_client, context
        )
        logger.info(f"[Chat] Agent response status: {agent_response.status}")
        logger.info(f"[Chat] Agent response message: {agent_response.message}")
        logger.info("=" * 60)

        # Update context with completion status
        context_manager.update_intent_context(
            conversation_id=request.conversation_id,
            intent_id=recognized.intent_id,
            confidence=recognized.confidence,
            reasoning=recognized.reasoning,
            progress=IntentProgress.COMPLETED
            if agent_response.status == TaskStatus.COMPLETED
            else IntentProgress.FAILED,
        )

        # Extract the actual response message from agent result
        # Priority: result.response > result.message > agent_response.message
        response_message = ""
        if agent_response.result:
            response_message = agent_response.result.get("response") or agent_response.result.get("message", "")
        if not response_message:
            response_message = agent_response.message or ""

        # Add assistant response to history
        if response_message:
            context_manager.add_assistant_message(
                request.conversation_id, response_message
            )

        return ChatResponse(
            conversation_id=request.conversation_id,
            intent=recognized,
            response=agent_response,
            message=response_message,
        )

    except Exception as e:
        logger.error(f"Error processing chat request: {e}", exc_info=True)

        # Return error as a proper JSON response
        from orchestrator.models.intent import RecognizedIntent

        error_intent = RecognizedIntent(
            intent_id="system_error",
            confidence=0.0,
            reasoning=f"System error: {str(e)}",
            extracted_parameters={},
            alternative_intents=[],
        )

        return ChatResponse(
            conversation_id=request.conversation_id,
            intent=error_intent,
            response=AgentResponse(
                task_id=str(uuid.uuid4()),
                status=TaskStatus.FAILED,
                error=str(e),
                message=f"Sorry, the system encountered an error: {str(e)}. Please check server logs or contact administrator.",
            ),
            message=f"Sorry, the system encountered an error: {str(e)}. Please check server logs or contact administrator.",
        )


async def _dispatch_to_agent(
    recognized,
    request: ChatRequest,
    agent_registry: AgentRegistry,
    a2a_client: A2AClient,
    context,
) -> AgentResponse:
    """Dispatch to agent via A2A protocol.

    Args:
        recognized: Recognized intent information
        request: Original chat request
        agent_registry: Agent registry to lookup agent cards
        a2a_client: A2A client for communication
        context: Conversation context

    Returns:
        AgentResponse from the agent
    """
    agent_id = recognized.agent_id
    if not agent_id:
        return AgentResponse(
            task_id=str(uuid.uuid4()),
            status=TaskStatus.FAILED,
            error="No agent configured for this intent",
            message="Sorry, could not find an agent to handle this request.",
        )

    # Get agent card from registry
    agent = agent_registry.get_agent(agent_id)
    if not agent:
        logger.error(f"Agent not found in registry: {agent_id}")
        return AgentResponse(
            task_id=str(uuid.uuid4()),
            status=TaskStatus.FAILED,
            error=f"Agent not found: {agent_id}",
            message=f"Sorry, agent {agent_id} not found.",
        )

    # Create task with conversation history
    task = Task(
        task_id=str(uuid.uuid4()),
        intent=recognized.intent_id,
        input={
            **recognized.extracted_parameters,
            "message": request.message,
            "patient_id": request.patient_id,
        },
        context={
            "conversation_id": request.conversation_id,
            "conversation_history": [
                {"role": msg.role, "content": msg.content}
                for msg in context.history[-10:]  # Last 10 messages
            ] if context.history else [],
            "patient_info": context.patient_context.model_dump() if context.patient_context else None,
        },
    )

    # Execute task via A2A
    agent_response = await a2a_client.run_task(
        agent=agent,
        task=task,
        passport=None,  # Passport/auth can be added later if needed
    )

    return agent_response
