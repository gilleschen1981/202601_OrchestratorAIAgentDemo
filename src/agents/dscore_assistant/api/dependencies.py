"""FastAPI dependencies for DSCore Assistant Agent."""
from agents.dscore_assistant.llm import AssistantLLMProvider
from agents.dscore_assistant.config import config
from agents.dscore_assistant.rag import DocumentStore, DocumentRetriever


_llm_provider: AssistantLLMProvider | None = None
_document_store: DocumentStore | None = None
_retriever: DocumentRetriever | None = None


def get_document_store() -> DocumentStore:
    """Get document store instance (singleton)."""
    global _document_store
    if _document_store is None:
        _document_store = DocumentStore()
    return _document_store


def get_retriever() -> DocumentRetriever:
    """Get document retriever instance (singleton)."""
    global _retriever
    if _retriever is None:
        _retriever = DocumentRetriever(get_document_store())
    return _retriever


def get_llm_provider() -> AssistantLLMProvider:
    """Get LLM provider instance (singleton) with RAG support."""
    global _llm_provider
    if _llm_provider is None:
        _llm_provider = AssistantLLMProvider(
            model_name=config.llm_model,
            temperature=config.assistant_llm_temperature,
            max_tokens=config.assistant_llm_max_tokens,
            system_prompt=config.assistant_system_prompt,
            project_id=config.google_project_id if config.google_project_id else None,
            retriever=get_retriever(),
        )
    return _llm_provider
