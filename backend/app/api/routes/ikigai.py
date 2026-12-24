"""Explicitly consented, locally redacted Ikigai synthesis."""
from __future__ import annotations

import hashlib
import json
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.api.routes.profile import _snapshot
from app.db.session import get_db
from app.models.profile import CareerProfile, ProfileVersion
from app.models.ikigai_synthesis_consent import IkigaiSynthesisConsent
from app.services.ai_providers import PROVIDERS
from app.services.ai_usage import record_usage
from app.services.dashboard_chat import search_terms
from app.services.ikigai_synthesis import synthesize_with_provider
from app.services.job_evaluation import payload_digest
from app.services.privacy import redact_personal_data, require_reviewed_redacted_text

router = APIRouter(prefix="/ikigai", tags=["Ikigai-Synthese"])


class PreviewInput(BaseModel):
    provider: str = Field(pattern="^(openai|anthropic|gemini|claude_code)$")
    model: str = Field(min_length=1, max_length=120)


class RunInput(PreviewInput):
    review_token: str = Field(min_length=40, max_length=100)
    confirmed_by_user: bool


def _build_payload(db: Session) -> tuple[CareerProfile, dict, list[dict]]:
    profile = db.scalar(select(CareerProfile).order_by(CareerProfile.created_at).limit(1))
    if profile is None:
        raise HTTPException(status_code=404, detail="Kein Karriereprofil vorhanden.")
    interview = (profile.ikigai or {}).get("interview") or {}
    answers = interview.get("answers") or {}
    if not interview.get("completed") or not any(isinstance(v, str) and v.strip() for v in answers.values()):
        raise HTTPException(status_code=409, detail="Bitte beantworte und speichere zuerst das Ikigai-Interview.")
    # Career-relevant demographic context is included for realistic options.
    # Free-text life circumstances are kept local because they may contain sensitive details.
    demographics = interview.get("demographics") or {}
    safe_demographics = {
        key: demographics.get(key) for key in (
            "age_range", "region", "current_situation", "education_context",
            "experience_context", "languages_context", "mobility_context",
        ) if isinstance(demographics.get(key), str) and demographics.get(key).strip()
    }
    safe_source = {
        "career_profile": {
            "professional_summary": profile.professional_summary,
            "work_history": profile.work_history,
            "education": profile.education,
            "skills": profile.skills,
            "languages": profile.languages,
            "interests": profile.interests,
            "values": profile.values,
            "preferences": profile.preferences,
        },
        "career_relevant_context": safe_demographics,
        "ikigai_interview_answers": answers,
        "note": "Freitext zu privaten Lebensumständen wurde lokal zurückgehalten.",
    }
    private_values = {}
    if profile.full_name:
        private_values["name"] = [profile.full_name]
    scanned = redact_personal_data(json.dumps(safe_source, ensure_ascii=False), personal_values=private_values)
    try:
        require_reviewed_redacted_text(scanned["redacted_text"], confirmed_by_user=True, personal_values=private_values)
    except ValueError:
        raise HTTPException(status_code=422, detail="Die lokale Datenschutzprüfung ist fehlgeschlagen. Es wurde nichts übertragen.") from None
    try:
        redacted_payload = json.loads(scanned["redacted_text"])
    except json.JSONDecodeError:
        raise HTTPException(status_code=422, detail="Die redigierte Vorschau konnte nicht erstellt werden.") from None
    if len(json.dumps(redacted_payload, ensure_ascii=False)) > 60_000:
        raise HTTPException(status_code=413, detail="Das Interview ist zu umfangreich für eine einzelne Synthese.")
    return profile, redacted_payload, scanned["findings"]


@router.get("/search-terms")
def get_search_terms(db: Session = Depends(get_db)):
    return search_terms(db.scalar(select(CareerProfile).order_by(CareerProfile.created_at).limit(1)))


@router.delete("", status_code=204)
def delete_ikigai(db: Session = Depends(get_db)):
    """Antworten und Auswertung endgültig entfernen, auch aus früheren Profilversionen."""
    profile = db.scalar(select(CareerProfile).order_by(CareerProfile.created_at).limit(1))
    if profile is None or not profile.ikigai:
        return
    profile.ikigai = {}
    profile.version += 1
    profile.ai_reviewed_for_context = False
    for version in db.scalars(select(ProfileVersion).where(ProfileVersion.profile_id == profile.id)).all():
        version.snapshot = {**(version.snapshot or {}), "ikigai": {}}
    db.add(ProfileVersion(
        profile_id=profile.id, version=profile.version,
        snapshot=_snapshot(profile), change_note="Ikigai gelöscht",
    ))
    db.commit()


@router.post("/synthesis/preview")
def preview_synthesis(data: PreviewInput, db: Session = Depends(get_db)):
    if data.provider != "claude_code" and not PROVIDERS.get(data.provider):
        raise HTTPException(status_code=422, detail="Unbekannter KI-Anbieter.")
    profile, payload, findings = _build_payload(db)
    digest = payload_digest({"provider": data.provider, "model": data.model, "profile_version": profile.version, "payload": payload})
    token = secrets.token_urlsafe(36)
    db.add(IkigaiSynthesisConsent(
        token_hash=hashlib.sha256(token.encode()).hexdigest(),
        review_digest=digest, profile_version=profile.version,
        provider=data.provider, model=data.model,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=15),
    ))
    db.commit()
    return {
        "payload": payload, "findings": findings, "review_digest": digest, "review_token": token,
        "provider": data.provider, "model": data.model, "profile_version": profile.version,
        "requires_manual_confirmation": True,
        "excluded_fields": ["Freitext zu privaten Lebensumständen und Betreuungspflichten"],
        "notice": "Prüfe die vollständige redigierte Vorschau. Beruflich relevante Kontextangaben wie Altersgruppe, Region, Ausbildung, Erfahrung, Sprachen und Mobilität sind enthalten, damit die Vorschläge realistisch werden. Freitext zu privaten Lebensumständen bleibt lokal. Nur diese Vorschau wird nach deiner ausdrücklichen Bestätigung einmalig an den gewählten KI-Anbieter übertragen. Die Freigabe gilt 15 Minuten. Der Anbieter kann Daten nach seinen eigenen Bedingungen verarbeiten.",
    }


@router.post("/synthesis/run")
async def run_synthesis(data: RunInput, db: Session = Depends(get_db)):
    if not data.confirmed_by_user:
        raise HTTPException(status_code=400, detail="Bitte bestätige die geprüfte Vorschau ausdrücklich.")
    profile, payload, _ = _build_payload(db)
    digest = payload_digest({"provider": data.provider, "model": data.model, "profile_version": profile.version, "payload": payload})
    token_hash = hashlib.sha256(data.review_token.encode()).hexdigest()
    consent = db.scalar(select(IkigaiSynthesisConsent).where(
        IkigaiSynthesisConsent.token_hash == token_hash,
        IkigaiSynthesisConsent.provider == data.provider,
        IkigaiSynthesisConsent.model == data.model,
    ))
    if consent is None or consent.review_digest != digest or consent.profile_version != profile.version:
        raise HTTPException(status_code=409, detail="Die Vorschau passt nicht mehr zu deinem Profil. Bitte erstelle sie erneut.")
    expires = consent.expires_at if consent.expires_at.tzinfo else consent.expires_at.replace(tzinfo=timezone.utc)
    if expires <= datetime.now(timezone.utc):
        raise HTTPException(status_code=409, detail="Die Freigabe ist abgelaufen. Bitte erstelle eine neue Vorschau.")
    now = datetime.now(timezone.utc)
    consumed = db.execute(update(IkigaiSynthesisConsent).where(
        IkigaiSynthesisConsent.id == consent.id, IkigaiSynthesisConsent.used_at.is_(None)
    ).values(used_at=now).execution_options(synchronize_session=False))
    if consumed.rowcount != 1:
        db.rollback()
        raise HTTPException(status_code=409, detail="Diese Freigabe wurde bereits verwendet.")
    db.commit()
    try:
        result = await synthesize_with_provider(data.provider, data.model, payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None
    usage = result.pop("_usage", None)
    record_usage(db, "ikigai_synthesis", data.provider, data.model, usage)
    profile.ikigai = {**(profile.ikigai or {}), "synthesis": {
        "result": result, "provider": data.provider, "model": data.model,
        "source_profile_version": profile.version, "created_at": now.isoformat(),
        "data_scope": "redacted_interview_and_career_facts_with_career_context",
    }}
    profile.version += 1
    db.add(ProfileVersion(
        profile_id=profile.id,
        version=profile.version,
        snapshot={
            "full_name": profile.full_name,
            "professional_summary": profile.professional_summary,
            "work_history": profile.work_history,
            "education": profile.education,
            "skills": profile.skills,
            "languages": profile.languages,
            "interests": profile.interests,
            "values": profile.values,
            "preferences": profile.preferences,
            "ikigai": profile.ikigai,
            "likert_assessments": profile.likert_assessments,
            "ai_reviewed_for_context": profile.ai_reviewed_for_context,
            "version": profile.version,
        },
        change_note="Ikigai-KI-Synthese erstellt",
    ))
    db.commit()
    return {"success": True, "synthesis": result, "provider": data.provider, "model": data.model,
            "profile_version": profile.version, "created_at": now.isoformat()}
