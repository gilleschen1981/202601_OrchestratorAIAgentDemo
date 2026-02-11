"""Health check endpoint for DSCore Assistant Agent."""
from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "dscore-assistant-agent",
        "version": "1.0.0",
    }


@router.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "DSCore Assistant Agent",
        "description": "Fallback agent for general assistance and unknown intents",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "a2a": "/agent/assistant",
            "docs": "/docs",
        },
    }
