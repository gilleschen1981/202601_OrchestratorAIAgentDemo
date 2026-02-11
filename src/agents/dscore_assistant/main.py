"""DSCore Assistant Agent - FastAPI entry point."""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from agents.base import create_agent_app
from agents.dscore_assistant.api.routes import a2a, documents, health
from agents.dscore_assistant.config import config
from agents.dscore_assistant.api.dependencies import get_document_store, get_llm_provider

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events."""
    # Startup: initialize components
    try:
        # Initialize document store with mock documents
        doc_store = get_document_store()
        doc_count = len(doc_store.list_documents())
        logger.info(f"✓ Initialized document store with {doc_count} documents")

        # Initialize LLM provider with RAG
        llm_provider = get_llm_provider()
        logger.info(f"✓ Initialized LLM provider with model: {config.llm_model}")
        logger.info(f"✓ RAG enabled: True")

        # Test LLM connection with a simple call
        await llm_provider.generate_response(
            user_message="Hello", conversation_history=None, context=None
        )
        logger.info(f"✓ LLM provider test successful")

    except Exception as e:
        logger.error(f"✗ Failed to initialize: {e}")
        logger.warning("Agent will start but some features may not work")

    yield

    # Shutdown
    logger.info("Shutting down DSCore Assistant Agent")


# Create FastAPI app
app = create_agent_app(
    title="DSCore Assistant Agent",
    description="Fallback agent for general assistance and unknown intents",
    version="1.0.0",
)

# Set lifespan
app.router.lifespan_context = lifespan

# Include routes
app.include_router(a2a.router, tags=["A2A"])
app.include_router(health.router, tags=["Health"])
app.include_router(documents.router, tags=["Documents"])


def main():
    """Run the agent server."""
    import uvicorn

    logger.info(f"Starting DSCore Assistant Agent on {config.assistant_host}:{config.assistant_port}")
    uvicorn.run(
        "agents.dscore_assistant.main:app",
        host=config.assistant_host,
        port=config.assistant_port,
        reload=True,
    )


if __name__ == "__main__":
    main()
