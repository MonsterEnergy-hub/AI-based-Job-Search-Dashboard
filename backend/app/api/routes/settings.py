from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.ai_providers import delete_api_key, provider_status
from app.services.master_knowledge import reset_master_knowledge_settings

router = APIRouter(prefix="/settings", tags=["Anwendungseinstellungen"])


class ResetSettingsInput(BaseModel):
    confirmation: Literal["EINSTELLUNGEN ZURÜCKSETZEN"]


@router.post("/reset")
def reset_settings(payload: ResetSettingsInput, db: Session = Depends(get_db)):
    if payload.confirmation != "EINSTELLUNGEN ZURÜCKSETZEN":
        raise HTTPException(status_code=400, detail='Bitte exakt "EINSTELLUNGEN ZURÜCKSETZEN" bestätigen.')

    reset_master_knowledge_settings(db)
    failed_keyring_providers = []
    for provider in ("openai", "anthropic", "gemini"):
        if not delete_api_key(provider):
            failed_keyring_providers.append(provider)

    environment_providers = [
        item["name"] for item in provider_status()
        if item["storage"] == "Umgebungsvariable"
    ]
    return {
        "success": True,
        "message": "Die CareerOS-Einstellungen wurden auf Standardwerte zurückgesetzt.",
        "environment_providers_retained": environment_providers,
        "keyring_providers_not_cleared": failed_keyring_providers,
        "profile_preserved": True,
        "knowledge_documents_preserved": True,
        "ai_approvals_reset": True,
        "application_data_preserved": True,
    }
