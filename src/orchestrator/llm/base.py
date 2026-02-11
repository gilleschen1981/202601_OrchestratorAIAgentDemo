"""LLM Provider base class - abstract interface for LLM providers."""

from abc import ABC, abstractmethod
from typing import AsyncIterator

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage


class LLMProvider(ABC):
    """Abstract base class for LLM providers.

    Provides a unified interface for different LLM backends
    (Gemini for international, Qwen for China, etc.)
    """

    @property
    @abstractmethod
    def default_model(self) -> str:
        """Default model name for this provider."""
        pass

    @abstractmethod
    def get_chat_model(self, model_name: str | None = None) -> BaseChatModel:
        """Get a LangChain chat model instance.

        Args:
            model_name: Optional model name. Uses default if not specified.

        Returns:
            BaseChatModel instance.
        """
        pass

    @abstractmethod
    async def generate(
        self,
        messages: list[BaseMessage],
        model_name: str | None = None,
        **kwargs,
    ) -> str:
        """Generate a response from messages.

        Args:
            messages: List of LangChain messages.
            model_name: Optional model name override.
            **kwargs: Additional generation parameters.

        Returns:
            Generated text response.
        """
        pass

    @abstractmethod
    async def stream(
        self,
        messages: list[BaseMessage],
        model_name: str | None = None,
        **kwargs,
    ) -> AsyncIterator[str]:
        """Stream a response from messages.

        Args:
            messages: List of LangChain messages.
            model_name: Optional model name override.
            **kwargs: Additional generation parameters.

        Yields:
            Text chunks as they are generated.
        """
        pass

    async def generate_json(
        self,
        messages: list[BaseMessage],
        model_name: str | None = None,
        **kwargs,
    ) -> dict:
        """Generate a JSON response.

        Args:
            messages: List of LangChain messages.
            model_name: Optional model name override.
            **kwargs: Additional generation parameters.

        Returns:
            Parsed JSON response as dict.
        """
        import json

        response = await self.generate(messages, model_name, **kwargs)

        # Try to extract JSON from response
        response = response.strip()
        if response.startswith("```json"):
            response = response[7:]
        if response.startswith("```"):
            response = response[3:]
        if response.endswith("```"):
            response = response[:-3]

        return json.loads(response.strip())
