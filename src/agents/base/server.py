"""Base FastAPI server for agents."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


def create_agent_app(
    title: str,
    description: str,
    version: str = "1.0.0",
) -> FastAPI:
    """
    Create a FastAPI app for an agent.

    Args:
        title: Application title
        description: Application description
        version: Application version

    Returns:
        FastAPI application instance
    """
    app = FastAPI(
        title=title,
        description=description,
        version=version,
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    return app
