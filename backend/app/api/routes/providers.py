from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services import claude_code
from app.services.ai_providers import PROVIDERS, delete_api_key, provider_status, save_api_key, test_provider
from app.services.job_evaluation import list_provider_models
from app.services.ai_orchestrator import recommend_model

router = APIRouter(prefix="/providers", tags=["KI-Verbindungen"])
KeyProviderId = Literal["openai", "anthropic", "gemini"]
ProviderId = Literal["openai", "anthropic", "gemini", "claude_code", "codex"]


class ProviderKeyInput(BaseModel):
    api_key: str = Field(min_length=12, max_length=500)


@router.get("")
def list_providers():
    return provider_status()


@router.get("/{provider}/models")
async def get_provider_models(
    provider: ProviderId,
    task: Literal["job_evaluation", "cv_optimization", "chat"] = "job_evaluation",
):
    try:
        models = await list_provider_models(provider)
        if provider == claude_code.PROVIDER_ID:
            return {"provider": provider, "models": models, "recommendation": {
                "model": claude_code.DEFAULT_MODELS[task], "quality_tier": "balanced",
                "reason": "Sparsame Empfehlung, damit dein Abo-Kontingent länger reicht. Du kannst das Modell jederzeit ändern.",
            }}
        if provider == "codex":
            return {"provider": provider, "models": models, "recommendation": {
                "model": models[0] if models else None, "quality_tier": "balanced",
                "reason": "Sparsame Empfehlung für dein Abo-Kontingent.",
            }}
        return {"provider": provider, "models": models, "recommendation": recommend_model(models, "job_evaluation" if task == "chat" else task)}
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from None


@router.put("/{provider}")
def connect_provider(provider: KeyProviderId, payload: ProviderKeyInput):
    try:
        save_api_key(provider, payload.api_key.strip())
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"success": True, "message": "API-Schlüssel sicher im lokalen Schlüsselbund gespeichert."}


@router.delete("/{provider}")
def disconnect_provider(provider: KeyProviderId):
    delete_api_key(provider)
    return {"success": True, "message": "Lokale Verbindung entfernt."}


@router.post("/{provider}/test")
async def check_provider(provider: ProviderId):
    return await test_provider(provider)
