from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.privacy import redact_personal_data

router = APIRouter(prefix="/privacy", tags=["Lokaler Datenschutz"])


class PrivacyScanInput(BaseModel):
    text: str = Field(min_length=1, max_length=200_000)
    personal_values: dict[str, list[str]] = Field(default_factory=dict)


@router.post("/scan")
def scan_text(payload: PrivacyScanInput):
    """Scan/redact text locally. This endpoint never calls an external provider."""
    return redact_personal_data(payload.text, payload.personal_values)
