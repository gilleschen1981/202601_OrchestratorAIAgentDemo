"""LLM interaction logging utilities."""

import logging
from typing import Any

from langchain_core.messages import BaseMessage

logger = logging.getLogger(__name__)


class LLMLogger:
    """Utility class for logging LLM interactions in a readable format."""

    @staticmethod
    def format_messages(messages: list[BaseMessage]) -> str:
        """Format LangChain messages for logging.

        Args:
            messages: List of LangChain messages.

        Returns:
            Formatted string representation of messages.
        """
        formatted = []
        for i, msg in enumerate(messages):
            role = msg.__class__.__name__.replace("Message", "").upper()
            content = str(msg.content)
            # Truncate very long content for readability
            if len(content) > 2000:
                content = content[:2000] + f"\n... (truncated, total {len(content)} chars)"
            formatted.append(f"[{role}]:\n{content}")

        return "\n\n".join(formatted)

    @staticmethod
    def log_llm_call(
        messages: list[BaseMessage],
        model_name: str,
        response: str | None = None,
        error: Exception | None = None,
    ) -> None:
        """Log an LLM call with request and response.

        Args:
            messages: Input messages sent to LLM.
            model_name: Name of the model used.
            response: LLM response (if successful).
            error: Exception (if failed).
        """
        separator = "=" * 80

        # Log request
        logger.info(f"\n{separator}")
        logger.info(f"🤖 LLM REQUEST - Model: {model_name}")
        logger.info(f"{separator}")
        logger.info(f"\n{LLMLogger.format_messages(messages)}\n")

        # Log response or error
        if error:
            logger.error(f"\n{separator}")
            logger.error(f"❌ LLM ERROR")
            logger.error(f"{separator}")
            logger.error(f"Error: {str(error)}\n")
        elif response:
            logger.info(f"\n{separator}")
            logger.info(f"✅ LLM RESPONSE")
            logger.info(f"{separator}")
            # Truncate very long responses
            if len(response) > 2000:
                logger.info(f"{response[:2000]}\n... (truncated, total {len(response)} chars)\n")
            else:
                logger.info(f"{response}\n")

    @staticmethod
    def log_parsed_json(data: dict[str, Any], description: str = "Parsed JSON") -> None:
        """Log parsed JSON data.

        Args:
            data: Dictionary to log.
            description: Description of the data.
        """
        import json

        separator = "-" * 80
        logger.info(f"\n{separator}")
        logger.info(f"📋 {description}")
        logger.info(f"{separator}")
        logger.info(f"\n{json.dumps(data, indent=2, ensure_ascii=False)}\n")
