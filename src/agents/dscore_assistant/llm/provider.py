"""LLM Provider for DSCore Assistant Agent with RAG support."""
import logging
from typing import TYPE_CHECKING, Optional, List, Dict, Any

import google.auth
from langchain_core.messages import BaseMessage, SystemMessage, HumanMessage, AIMessage
from langchain_google_genai import ChatGoogleGenerativeAI

if TYPE_CHECKING:
    from agents.dscore_assistant.rag.retriever import DocumentRetriever

logger = logging.getLogger(__name__)


class AssistantLLMProvider:
    """LLM provider for the Assistant Agent using Google Gemini with RAG."""

    def __init__(
        self,
        model_name: str = "gemini-2.0-flash-exp",
        temperature: float = 0.7,
        max_tokens: int = 2048,
        system_prompt: Optional[str] = None,
        project_id: Optional[str] = None,
        retriever: Optional["DocumentRetriever"] = None,
    ):
        """
        Initialize the LLM provider.

        Args:
            model_name: Gemini model to use
            temperature: Sampling temperature (0.0-1.0)
            max_tokens: Maximum tokens to generate
            system_prompt: System prompt for the assistant
            project_id: GCP project ID (auto-detected if not provided)
            retriever: Optional document retriever for RAG
        """
        self.model_name = model_name
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.system_prompt = system_prompt or "You are a helpful AI assistant."
        self._retriever = retriever

        # Get Google Cloud credentials
        self._credentials, detected_project = google.auth.default()
        self._project_id = project_id or detected_project

        logger.info(
            f"Initialized AssistantLLMProvider with model: {model_name}, "
            f"project: {self._project_id}, RAG enabled: {retriever is not None}"
        )

    def set_retriever(self, retriever: "DocumentRetriever"):
        """Set the document retriever for RAG.

        Args:
            retriever: Document retriever instance
        """
        self._retriever = retriever
        logger.info("Document retriever set for RAG")

    def _get_chat_model(self) -> ChatGoogleGenerativeAI:
        """Get a configured LangChain chat model instance."""
        return ChatGoogleGenerativeAI(
            model=self.model_name,
            credentials=self._credentials,
            temperature=self.temperature,
            max_output_tokens=self.max_tokens,
        )

    async def generate_response(
        self,
        user_message: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        context: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Generate a response to the user message with RAG support.

        Args:
            user_message: User's input message
            conversation_history: Optional conversation history
                Format: [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]
            context: Optional context information (patient info, user info, etc.)

        Returns:
            Generated response text
        """
        try:
            # Build messages
            messages: List[BaseMessage] = []

            # Start with system prompt
            system_content = self.system_prompt

            # Add RAG context if retriever is available
            if self._retriever:
                retrieved_docs = self._retriever.retrieve(user_message, top_k=3)
                if retrieved_docs:
                    rag_context = self._retriever.format_context(retrieved_docs)
                    system_content += f"\n\n{rag_context}"
                    logger.info(f"RAG: Retrieved {len(retrieved_docs)} documents")

            # Add session context if available
            if context:
                system_content += "\n\n## Current Session Context"
                if "user_info" in context:
                    system_content += f"\nUser Info: {context['user_info']}"
                if "patient_info" in context:
                    system_content += f"\nPatient Info: {context['patient_info']}"
                if "session_info" in context:
                    system_content += f"\nSession Info: {context['session_info']}"

            messages.append(SystemMessage(content=system_content))

            # Add conversation history
            if conversation_history:
                for msg in conversation_history[-10:]:  # Keep last 10 messages
                    if msg["role"] == "user":
                        messages.append(HumanMessage(content=msg["content"]))
                    elif msg["role"] == "assistant":
                        messages.append(AIMessage(content=msg["content"]))

            # Add current user message
            messages.append(HumanMessage(content=user_message))

            # Generate response
            model = self._get_chat_model()
            response = await model.ainvoke(messages)

            logger.info(f"Generated response for user message: {user_message[:50]}...")
            return str(response.content)

        except Exception as e:
            logger.error(f"Error generating response: {e}", exc_info=True)
            raise

