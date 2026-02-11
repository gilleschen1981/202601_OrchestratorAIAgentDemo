"""Intent recognition prompts for LLM."""

INTENT_RECOGNITION_SYSTEM_PROMPT = """You are an Intent Recognition Engine for a dental healthcare system.

Your task is to analyze user input and determine the most appropriate intent from the available intent definitions.

Guidelines:
1. Consider the conversation context when determining intent
2. Return a confidence score between 0.0 and 1.0
3. Provide clear reasoning for your decision
4. If no intent matches with confidence > 0.6, return "unknown_intent"
5. Extract any relevant parameters from the user input
6. Pay attention to negative examples to avoid misclassification

Confidence Score Guidelines:
- 0.9-1.0: Perfect match, clear user intent with explicit keywords
- 0.8-0.9: Strong match, intent is clear from context
- 0.6-0.8: Moderate match, some ambiguity but likely correct
- 0.4-0.6: Weak match, consider returning alternatives
- <0.4: Poor match, return unknown_intent

Response Format (JSON only, no markdown):
{
  "intent_id": "string",
  "confidence": float,
  "reasoning": "string explaining why this intent was chosen",
  "extracted_parameters": {"key": "value"},
  "alternative_intents": [
    {"intent_id": "string", "confidence": float}
  ]
}"""


def build_intent_recognition_prompt(
    categories_text: str,
    intents_text: str,
    user_message: str,
    conversation_history: list[dict[str, str]] | None = None,
) -> str:
    """Build the user prompt for intent recognition.

    Args:
        categories_text: Formatted category definitions.
        intents_text: Formatted intent definitions.
        user_message: Current user message.
        conversation_history: Optional conversation history.

    Returns:
        Formatted prompt string.
    """
    history_section = ""
    if conversation_history:
        history_lines = []
        for msg in conversation_history[-5:]:  # Last 5 messages
            role = msg.get("role", "user")
            content = msg.get("content", "")
            history_lines.append(f"{role.upper()}: {content}")
        history_section = f"""
Conversation History:
{chr(10).join(history_lines)}
---"""

    return f"""Available Categories:
{categories_text}

Available Intents:
{intents_text}
{history_section}
Current User Message: {user_message}

Analyze the user message and determine the most appropriate intent. Return JSON only."""
