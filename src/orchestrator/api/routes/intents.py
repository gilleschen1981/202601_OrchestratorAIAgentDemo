"""Intent management endpoints."""

from fastapi import APIRouter, Depends

from orchestrator.api.dependencies import get_intent_registry
from orchestrator.models.request import IntentSummary
from orchestrator.registry.intent_registry import IntentRegistry

router = APIRouter(prefix="/api/v1/intents", tags=["Intents"])


@router.get("", response_model=list[IntentSummary])
async def list_intents(
    registry: IntentRegistry = Depends(get_intent_registry),
) -> list[IntentSummary]:
    """List all available intents."""
    intents = registry.get_all_intents()
    return [
        IntentSummary(
            id=intent.id,
            name=intent.name,
            category=intent.category,
            description=intent.description,
            agent_id=intent.agent_id,
        )
        for intent in intents
    ]


@router.get("/categories")
async def list_categories(
    registry: IntentRegistry = Depends(get_intent_registry),
) -> list[dict]:
    """List all intent categories."""
    categories = registry.get_all_categories()
    return [cat.model_dump() for cat in categories]


@router.post("/reload")
async def reload_intents(
    registry: IntentRegistry = Depends(get_intent_registry),
) -> dict:
    """Reload intents from configuration files (hot reload)."""
    registry.reload()
    return {
        "status": "reloaded",
        "intent_count": len(registry.get_all_intents()),
        "category_count": len(registry.get_all_categories()),
    }
