"""Google Gemini LLM Provider - uses gcloud auth credentials."""

import logging
from typing import AsyncIterator

import google.auth
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from orchestrator.llm.base import LLMProvider
from orchestrator.utils.llm_logger import LLMLogger

logger = logging.getLogger(__name__)


class GeminiProvider(LLMProvider):
    """Google Gemini Provider using Application Default Credentials.

    Uses credentials from `gcloud auth login` or service account.
    """

    def __init__(
        self,
        default_model: str = "gemini-2.0-flash",
        project_id: str | None = None,
    ):
        """Initialize Gemini provider.

        Args:
            default_model: Default model to use.
            project_id: Optional GCP project ID. Auto-detected if not provided.
        """
        self._default_model = default_model
        self._credentials, detected_project = google.auth.default()
        self._project_id = project_id or detected_project

        logger.info(
            f"Initialized GeminiProvider with project: {self._project_id}, "
            f"model: {self._default_model}"
        )

    @property
    def default_model(self) -> str:
        """Default model name."""
        return self._default_model

    @property
    def project_id(self) -> str | None:
        """GCP project ID."""
        return self._project_id

    def get_chat_model(self, model_name: str | None = None) -> BaseChatModel:
        """Get a LangChain ChatGoogleGenerativeAI instance.

        Args:
            model_name: Model name. Defaults to gemini-2.0-flash.

        Returns:
            ChatGoogleGenerativeAI instance.
        """
        return ChatGoogleGenerativeAI(
            model=model_name or self._default_model,
            credentials=self._credentials,
            temperature=0.0,  # Deterministic for intent recognition
        )

    async def generate(
        self,
        messages: list[BaseMessage],
        model_name: str | None = None,
        **kwargs,
    ) -> str:
        """Generate a response using Gemini.

        Args:
            messages: List of LangChain messages.
            model_name: Optional model name override.
            **kwargs: Additional parameters (temperature, max_tokens, etc.)

        Returns:
            Generated text response.
        """
        model = self.get_chat_model(model_name)
        actual_model = model_name or self._default_model

        # Apply any additional kwargs
        if kwargs:
            model = model.bind(**kwargs)

        try:
            # Log request
            LLMLogger.log_llm_call(messages=messages, model_name=actual_model)

            # Call LLM
            response = await model.ainvoke(messages)
            response_text = str(response.content)

            # Log response
            LLMLogger.log_llm_call(
                messages=messages, model_name=actual_model, response=response_text
            )

            return response_text

        except Exception as e:
            # Log error
            LLMLogger.log_llm_call(
                messages=messages, model_name=actual_model, error=e
            )
            raise

    async def stream(
        self,
        messages: list[BaseMessage],
        model_name: str | None = None,
        **kwargs,
    ) -> AsyncIterator[str]:
        """Stream a response using Gemini.

        Args:
            messages: List of LangChain messages.
            model_name: Optional model name override.
            **kwargs: Additional parameters.

        Yields:
            Text chunks as they are generated.
        """
        model = self.get_chat_model(model_name)

        if kwargs:
            model = model.bind(**kwargs)

        async for chunk in model.astream(messages):
            if chunk.content:
                yield str(chunk.content)
