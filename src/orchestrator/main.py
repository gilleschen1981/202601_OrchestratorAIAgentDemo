"""FastAPI application entry point."""

import logging
import sys

from fastapi import FastAPI

from orchestrator.api.routes import chat, health, intents, ui
from orchestrator.config import config

# Configure logging with detailed output
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ],
    force=True,  # Override any existing configuration
)

# Set specific loggers to INFO to see LLM and A2A interactions
logging.getLogger("orchestrator.llm").setLevel(logging.INFO)
logging.getLogger("orchestrator.core").setLevel(logging.INFO)
logging.getLogger("orchestrator.utils.llm_logger").setLevel(logging.INFO)
logging.getLogger("orchestrator.a2a").setLevel(logging.INFO)
logging.getLogger("orchestrator.api").setLevel(logging.INFO)

# Reduce noise from other libraries
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logging.getLogger("uvicorn.access").setLevel(logging.WARNING)

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="Gen AI Orchestrator",
        description="Intent Recognition Service for DSCore AI Agent Ecosystem",
        version="0.1.0",
    )

    # Include routers
    app.include_router(health.router)
    app.include_router(intents.router)
    app.include_router(chat.router)
    app.include_router(ui.router)

    @app.on_event("startup")
    async def startup_event():
        """Initialize services on startup."""
        logger.info("Starting Gen AI Orchestrator...")

        # Pre-load registries (triggers dependency injection caching)
        from orchestrator.api.dependencies import (
            get_intent_registry,
            get_agent_registry,
        )

        intent_registry = get_intent_registry()
        agent_registry = get_agent_registry()

        logger.info(
            f"Loaded {len(intent_registry.get_all_intents())} intents, "
            f"{len(agent_registry.get_all_agents())} agents"
        )

    @app.on_event("shutdown")
    async def shutdown_event():
        """Cleanup on shutdown."""
        logger.info("Shutting down Gen AI Orchestrator...")

    return app


# Create app instance
app = create_app()


def main():
    """Run the application with uvicorn."""
    import uvicorn

    uvicorn.run(
        "orchestrator.main:app",
        host=config.host,
        port=config.port,
        reload=True,
    )


if __name__ == "__main__":
    main()
