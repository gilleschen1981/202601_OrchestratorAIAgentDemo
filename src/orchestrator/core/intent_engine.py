"""Intent Engine - LLM-based intent recognition."""

import json
import logging

from langchain_core.messages import HumanMessage, SystemMessage

from orchestrator.llm.base import LLMProvider
from orchestrator.llm.prompts.intent_recognition import (
    INTENT_RECOGNITION_SYSTEM_PROMPT,
    build_intent_recognition_prompt,
)
from orchestrator.models.context import ConversationContext
from orchestrator.models.intent import AlternativeIntent, RecognizedIntent
from orchestrator.registry.intent_registry import IntentRegistry
from orchestrator.utils.llm_logger import LLMLogger

logger = logging.getLogger(__name__)


# Confidence thresholds based on AD - Gen AI Orchestrator Q7
CONFIDENCE_THRESHOLD_HIGH = 0.8  # Direct execution
CONFIDENCE_THRESHOLD_MEDIUM = 0.6  # Execute with logging
CONFIDENCE_THRESHOLD_LOW = 0.4  # Return alternatives for confirmation

UNKNOWN_INTENT_ID = "unknown_intent"


class IntentEngine:
    """LLM-based Intent Recognition Engine.

    Uses LLM to analyze user input and determine the most appropriate intent
    based on registered intent definitions.
    """

    def __init__(
        self,
        llm_provider: LLMProvider,
        intent_registry: IntentRegistry,
    ):
        """Initialize the intent engine.

        Args:
            llm_provider: LLM provider for inference.
            intent_registry: Registry containing intent definitions.
        """
        self._llm = llm_provider
        self._registry = intent_registry

    async def recognize(
        self,
        user_message: str,
        context: ConversationContext | None = None,
    ) -> RecognizedIntent:
        """Recognize user intent from message.

        Args:
            user_message: The user's input message.
            context: Optional conversation context for multi-turn dialogue.

        Returns:
            RecognizedIntent with intent_id, confidence, and parameters.
        """
        logger.info(f"Recognizing intent for message: {user_message[:100]}...")

        # Build prompts
        categories_text = self._registry.get_categories_for_llm()
        intents_text = self._registry.get_intents_for_llm()

        conversation_history = None
        if context:
            conversation_history = context.get_history_for_llm()

        user_prompt = build_intent_recognition_prompt(
            categories_text=categories_text,
            intents_text=intents_text,
            user_message=user_message,
            conversation_history=conversation_history,
        )

        # Prepare messages for LLM
        messages = [
            SystemMessage(content=INTENT_RECOGNITION_SYSTEM_PROMPT),
            HumanMessage(content=user_prompt),
        ]

        try:
            # Call LLM for intent recognition
            response_dict = await self._llm.generate_json(messages)

            # Log parsed JSON response
            LLMLogger.log_parsed_json(response_dict, "Intent Recognition Result")

            result = self._parse_llm_response(response_dict)

            # Resolve agent_id from intent definition
            if result.intent_id != UNKNOWN_INTENT_ID:
                intent_def = self._registry.get_intent(result.intent_id)
                if intent_def:
                    result.agent_id = intent_def.agent_id
                else:
                    logger.warning(
                        f"LLM returned unregistered intent_id: {result.intent_id}, "
                        f"falling back to {UNKNOWN_INTENT_ID}"
                    )
                    result.intent_id = UNKNOWN_INTENT_ID

            logger.info(
                f"Recognized intent: {result.intent_id} "
                f"(confidence: {result.confidence:.2f})"
            )

            return result

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM response as JSON: {e}")
            return self._create_unknown_intent(
                reasoning=f"Failed to parse LLM response: {e}"
            )
        except Exception as e:
            logger.error(f"Intent recognition failed: {e}")
            return self._create_unknown_intent(reasoning=str(e))

    def _parse_llm_response(self, response: dict) -> RecognizedIntent:
        """Parse LLM response into RecognizedIntent.

        Args:
            response: Parsed JSON response from LLM.

        Returns:
            RecognizedIntent object.
        """
        intent_id = response.get("intent_id", UNKNOWN_INTENT_ID)
        confidence = float(response.get("confidence", 0.0))
        reasoning = response.get("reasoning", "")
        extracted_params = response.get("extracted_parameters", {})

        # Parse alternative intents
        alternatives = []
        for alt in response.get("alternative_intents", []):
            alternatives.append(
                AlternativeIntent(
                    intent_id=alt.get("intent_id", ""),
                    confidence=float(alt.get("confidence", 0.0)),
                )
            )

        # Apply confidence threshold logic
        if confidence < CONFIDENCE_THRESHOLD_LOW:
            intent_id = UNKNOWN_INTENT_ID

        return RecognizedIntent(
            intent_id=intent_id,
            confidence=confidence,
            reasoning=reasoning,
            extracted_parameters=extracted_params,
            alternative_intents=alternatives,
        )

    def _create_unknown_intent(self, reasoning: str) -> RecognizedIntent:
        """Create an unknown intent result.

        Args:
            reasoning: Reason for unknown intent.

        Returns:
            RecognizedIntent with unknown_intent ID.
        """
        return RecognizedIntent(
            intent_id=UNKNOWN_INTENT_ID,
            confidence=0.0,
            reasoning=reasoning,
            extracted_parameters={},
            alternative_intents=[],
        )

    def needs_confirmation(self, intent: RecognizedIntent) -> bool:
        """Check if intent needs user confirmation.

        Args:
            intent: Recognized intent to check.

        Returns:
            True if confidence is in the confirmation range.
        """
        return CONFIDENCE_THRESHOLD_LOW <= intent.confidence < CONFIDENCE_THRESHOLD_MEDIUM

    def should_execute(self, intent: RecognizedIntent) -> bool:
        """Check if intent should be executed directly.

        Args:
            intent: Recognized intent to check.

        Returns:
            True if confidence is above medium threshold.
        """
        return intent.confidence >= CONFIDENCE_THRESHOLD_MEDIUM

    def is_high_confidence(self, intent: RecognizedIntent) -> bool:
        """Check if intent has high confidence.

        Args:
            intent: Recognized intent to check.

        Returns:
            True if confidence is above high threshold.
        """
        return intent.confidence >= CONFIDENCE_THRESHOLD_HIGH
