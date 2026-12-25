"""Explicitly approved, evidence-grounded CV optimization."""
from __future__ import annotations

import hashlib
import io
import json
import re
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.cv_optimization import CVOptimizationConsent, CVOptimizationDraft
from app.models.master_knowledge import MasterKnowledgeItem
from app.models.profile import CareerProfile
from app.services.cv_optimization import optimize_cv_with_provider
from app.services.cv_export import export_placeholders, placeholder_mapping, compose_cv_text, render_cv_docx
from app.services.job_evaluation import payload_digest
from app.services.master_prompts import active_prompt
from app.services.master_knowledge import build_master_context, ensure_defaults
from app.services.privacy import redact_personal_data, require_reviewed_redacted_text
from app.services.ai_usage import record_usage

router = APIRouter(prefix="/cv-optimization", tags=["CV-Optimierung"])


class CVPreviewInput(BaseModel):
    source_item_id: str = Field(min_length=1, max_length=36)
    target_role: str = Field(min_length=2, max_length=250)
    target_job_description: str = Field(default="", max_length=30_000)
    provider: str = Field(pattern="^(openai|anthropic|gemini|claude_code)$")
    model: str = Field(min_length=1, max_length=120)
    manual_name: str = Field(default="", max_length=200)
    manual_private_values: list[str] = Field(default_factory=list, max_length=30)

    @field_validator("manual_name")
    @classmethod
    def validate_manual_name(cls, value: str) -> str:
        return value.strip()

    @field_validator("manual_private_values")
    @classmethod
    def validate_private_values(cls, values: list[str]) -> list[str]:
        cleaned = list(dict.fromkeys(value.strip() for value in values if value.strip()))
        if any(len(value) > 200 for value in cleaned):
            raise ValueError("Jede private Angabe darf maximal 200 Zeichen lang sein.")
        return cleaned

    @field_validator("target_role")
    @classmethod
    def validate_target_role(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Bitte eine Zielposition angeben.")
        return value.strip()


class CVRunInput(CVPreviewInput):
    review_token: str = Field(min_length=40, max_length=100)
    confirmed_by_user: bool


class DraftEditInput(BaseModel):
    summary: str = Field(max_length=5_000)
    suggestions: list[dict] = Field(max_length=25)


class CVExportInput(BaseModel):
    accepted_suggestion_indices: list[int] = Field(default_factory=list, max_length=25)
    restore_private_data: bool = False
    confirmed_by_user: bool
    confirmed_private_data_restore: bool = False

    @field_validator("accepted_suggestion_indices")
    @classmethod
    def validate_suggestion_indices(cls, values: list[int]) -> list[int]:
        if any(value < 0 for value in values) or len(values) != len(set(values)):
            raise ValueError("Die Auswahl der CV-Vorschläge ist ungültig.")
        return values


def _private_values(db: Session, manual: list[str], manual_name: str = "") -> dict[str, list[str]]:
    values: dict[str, list[str]] = {}
    profile = db.scalar(select(CareerProfile).order_by(CareerProfile.created_at).limit(1))
    if profile and profile.full_name and profile.full_name.strip():
        values.setdefault("name", []).append(profile.full_name.strip())
    for item in db.scalars(select(MasterKnowledgeItem)).all():
        for category, entries in (item.private_values or {}).items():
            values.setdefault(category, []).extend(
                value for value in entries if isinstance(value, str) and value.strip()
            )
    if manual_name:
        values.setdefault("name", []).append(manual_name)
    if manual:
        values.setdefault("manual_personal", []).extend(manual)
    return {key: list(dict.fromkeys(entries)) for key, entries in values.items()}


def _build_payload(db: Session, data: CVPreviewInput) -> tuple[dict, list[dict], MasterKnowledgeItem, str, dict[str, str]]:
    source = db.get(MasterKnowledgeItem, data.source_item_id)
    if source is None or source.source_type != "cv":
        raise HTTPException(status_code=404, detail="Der ausgewählte Lebenslauf wurde nicht gefunden.")
    if not source.active or not source.reviewed_for_ai:
        raise HTTPException(status_code=409, detail="Bitte aktiviere und prüfe den Lebenslauf zuerst im Bereich Master-Wissen.")
    ensure_defaults(db)
    retrieval_query = " ".join(filter(None, [data.target_role, data.target_job_description, source.title, source.ai_safe_content or ""]))
    context = build_master_context(db, query=retrieval_query)
    known = _private_values(db, data.manual_private_values, data.manual_name)
    # Fail closed unless the user has explicitly supplied at least one personal identifier
    # through the local profile, a knowledge item's private values, or this request.
    if not known.get("name"):
        raise HTTPException(
            status_code=409,
            detail="Bitte hinterlege deinen vollständigen Namen zuerst lokal im Karriereprofil oder im Master-Wissen, oder trage ihn im Feld «Dein Name» ein. Ohne diese explizite lokale Namenszuordnung bleibt die KI-Übertragung gesperrt.",
        )
    # Re-redact the original source locally so additional values entered on the CV page
    # are represented by placeholders in the stored export snapshot as well.
    original_source_text = source.original_content or source.ai_safe_content or ""
    source_scan = redact_personal_data(original_source_text, personal_values=known)
    source_placeholder_map: dict[str, str] = {}
    for finding in source_scan["findings"]:
        start, end = finding["start"], finding["end"]
        source_placeholder_map[finding["placeholder"]] = original_source_text[start:end]

    raw = {
        "task": "Lebenslauf für die Zielrolle optimieren; Sprache des Ausgangs-CV beibehalten; keine Fakten erfinden.",
        "master_prompt": active_prompt(db, "cv"),
        "target_role": data.target_role,
        "target_job_description": data.target_job_description,
        "source_cv": {"title": source.title, "content": source_scan["redacted_text"]},
        "career_master_context": context,
        "language_policy": "same_as_source_cv; no_translation",
        "truthfulness_policy": "Every suggested factual statement must be supported by exact evidence quotes from the source CV or approved master knowledge.",
    }
    serialized = json.dumps(raw, ensure_ascii=False, sort_keys=True)
    if len(serialized) > 120_000:
        raise HTTPException(status_code=413, detail="Die freigegebenen CV- und Master-Wissensdaten sind zu umfangreich. Bitte reduziere die Wissensquellen.")
    scan = redact_personal_data(serialized, personal_values=known)
    try:
        require_reviewed_redacted_text(scan["redacted_text"], confirmed_by_user=True, personal_values=known)
    except ValueError:
        raise HTTPException(status_code=422, detail="Datenschutzprüfung fehlgeschlagen. Die CV-Optimierung bleibt gesperrt.") from None
    return json.loads(scan["redacted_text"]), scan["findings"], source, source_scan["redacted_text"], source_placeholder_map


@router.get("/sources")
def list_cv_sources(db: Session = Depends(get_db)):
    items = db.scalars(
        select(MasterKnowledgeItem)
        .where(MasterKnowledgeItem.source_type == "cv")
        .order_by(MasterKnowledgeItem.created_at.desc())
    ).all()
    return [{
        "id": item.id, "title": item.title, "active": item.active,
        "reviewed_for_ai": item.reviewed_for_ai, "created_at": item.created_at,
    } for item in items]


@router.post("/preview")
def preview_cv_optimization(data: CVPreviewInput, db: Session = Depends(get_db)):
    safe_payload, findings, source, _, _ = _build_payload(db, data)
    digest = payload_digest({"provider": data.provider, "model": data.model, "payload": safe_payload})
    token = secrets.token_urlsafe(36)
    db.add(CVOptimizationConsent(
        source_item_id=source.id,
        token_hash=hashlib.sha256(token.encode("utf-8")).hexdigest(),
        review_digest=digest,
        provider=data.provider,
        model=data.model,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=15),
    ))
    db.commit()
    return {
        "payload": safe_payload, "findings": findings, "review_digest": digest,
        "review_token": token, "provider": data.provider, "model": data.model,
        "requires_manual_confirmation": True,
        "notice": "Nur diese redigierte Vorschau wird nach deiner ausdrücklichen Bestätigung an den gewählten KI-Anbieter übertragen. Die Sprache des Ausgangs-CV bleibt erhalten. Die Freigabe gilt einmalig 15 Minuten. Anbieter können stabile Prompt-Präfixe nach ihren eigenen Cache- und Aufbewahrungsregeln zwischenspeichern.",
    }


@router.post("/run")
async def run_cv_optimization(data: CVRunInput, db: Session = Depends(get_db)):
    if not data.confirmed_by_user:
        raise HTTPException(status_code=400, detail="Bitte prüfe zuerst die vollständige redigierte Vorschau.")
    safe_payload, _, source, export_source_content, private_placeholder_map = _build_payload(db, data)
    digest = payload_digest({"provider": data.provider, "model": data.model, "payload": safe_payload})
    token_hash = hashlib.sha256(data.review_token.encode("utf-8")).hexdigest()
    consent = db.scalar(select(CVOptimizationConsent).where(
        CVOptimizationConsent.token_hash == token_hash,
        CVOptimizationConsent.source_item_id == source.id,
        CVOptimizationConsent.provider == data.provider,
        CVOptimizationConsent.model == data.model,
    ))
    if consent is None or consent.review_digest != digest:
        raise HTTPException(status_code=409, detail="Die Freigabe passt nicht mehr zu diesen Daten. Bitte erstelle eine neue Vorschau.")
    expires_at = consent.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= datetime.now(timezone.utc):
        raise HTTPException(status_code=409, detail="Die Freigabe ist abgelaufen. Bitte erstelle eine neue Vorschau.")
    consumed = db.execute(
        update(CVOptimizationConsent)
        .where(CVOptimizationConsent.id == consent.id, CVOptimizationConsent.used_at.is_(None))
        .values(used_at=datetime.now(timezone.utc))
        .execution_options(synchronize_session=False)
    )
    if consumed.rowcount != 1:
        db.rollback()
        raise HTTPException(status_code=409, detail="Diese Freigabe wurde bereits verwendet. Bitte erstelle eine neue Vorschau.")
    db.commit()
    known = _private_values(db, data.manual_private_values, data.manual_name)
    try:
        require_reviewed_redacted_text(json.dumps(safe_payload, ensure_ascii=False), confirmed_by_user=True, personal_values=known)
        result = await optimize_cv_with_provider(data.provider, data.model, safe_payload)
        result_text = json.dumps(result, ensure_ascii=False)
        if redact_personal_data(result_text, personal_values=known)["findings"]:
            raise RuntimeError("Die KI-Antwort enthält mögliche persönliche Daten. Der Entwurf wurde aus Datenschutzgründen verworfen.")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None
    record_usage(db, "cv_optimization", data.provider, data.model, result.get("_usage"))
    draft = CVOptimizationDraft(
        source_item_id=source.id, source_title=source.title, target_role=data.target_role,
        provider=data.provider, model=data.model, summary=result["summary"],
        suggestions=result["suggestions"],
        export_source_content=export_source_content,
        private_placeholder_map=private_placeholder_map,
    )
    db.add(draft)
    db.commit()
    db.refresh(draft)
    return _draft_read(draft)


def _draft_read(draft: CVOptimizationDraft) -> dict:
    return {
        "id": draft.id, "source_item_id": draft.source_item_id, "source_title": draft.source_title,
        "target_role": draft.target_role, "provider": draft.provider, "model": draft.model,
        "summary": draft.summary, "suggestions": draft.suggestions,
        "created_at": draft.created_at, "updated_at": draft.updated_at,
    }


@router.get("/drafts")
def list_cv_drafts(db: Session = Depends(get_db)):
    drafts = db.scalars(select(CVOptimizationDraft).order_by(CVOptimizationDraft.created_at.desc()).limit(50)).all()
    return [_draft_read(draft) for draft in drafts]


@router.put("/drafts/{draft_id}")
def update_cv_draft(draft_id: str, data: DraftEditInput, db: Session = Depends(get_db)):
    draft = db.get(CVOptimizationDraft, draft_id)
    if draft is None:
        raise HTTPException(status_code=404, detail="CV-Entwurf nicht gefunden.")
    for suggestion in data.suggestions:
        if not isinstance(suggestion, dict):
            raise HTTPException(status_code=422, detail="Ungültiger Änderungsvorschlag.")
        for field in ("section", "original_text", "proposed_text", "rationale"):
            if not isinstance(suggestion.get(field), str) or len(suggestion[field]) > 5_000:
                raise HTTPException(status_code=422, detail="Ungültige Textfelder im Änderungsvorschlag.")
        evidence = suggestion.get("evidence")
        if not isinstance(evidence, list) or not evidence or len(evidence) > 10 or any(not isinstance(item, str) or not item or len(item) > 1_000 for item in evidence):
            raise HTTPException(status_code=422, detail="Jeder Vorschlag muss seine ursprünglichen Belege in gültiger Form behalten.")
    draft.summary = data.summary
    draft.suggestions = data.suggestions
    db.commit()
    db.refresh(draft)
    return _draft_read(draft)



def _draft_and_source(db: Session, draft_id: str) -> tuple[CVOptimizationDraft, MasterKnowledgeItem]:
    draft = db.get(CVOptimizationDraft, draft_id)
    if draft is None:
        raise HTTPException(status_code=404, detail="CV-Entwurf nicht gefunden.")
    source = db.get(MasterKnowledgeItem, draft.source_item_id)
    if source is None or source.source_type != "cv":
        raise HTTPException(status_code=404, detail="Der ursprüngliche Lebenslauf wurde nicht gefunden.")
    if not draft.export_source_content:
        raise HTTPException(
            status_code=409,
            detail="Dieser ältere Entwurf enthält noch keine sichere lokale Datenschutzfassung. Bitte erstelle die CV-Optimierung erneut, bevor du ihn exportierst.",
        )
    return draft, source


@router.get("/drafts/{draft_id}/export-preview")
def preview_cv_export(draft_id: str, db: Session = Depends(get_db)):
    draft, source = _draft_and_source(db, draft_id)
    placeholders = export_placeholders(source, draft)
    try:
        mapping = placeholder_mapping(source, draft)
        can_restore = all(item["placeholder"] in mapping for item in placeholders)
    except ValueError:
        can_restore = False
    return {
        "draft_id": draft.id,
        "source_title": source.title,
        "target_role": draft.target_role,
        "placeholders": placeholders,
        "can_restore_private_data": can_restore,
        "notice": "Der DOCX-Export wird lokal erstellt. Die Originaldatei bleibt unverändert. Persönliche Angaben werden nur dann lokal eingesetzt, wenn du dies ausdrücklich bestätigst.",
    }


@router.post("/drafts/{draft_id}/export")
def export_cv_draft(draft_id: str, data: CVExportInput, db: Session = Depends(get_db)):
    if not data.confirmed_by_user:
        raise HTTPException(status_code=400, detail="Bitte bestätige den DOCX-Export ausdrücklich.")
    if data.restore_private_data and not data.confirmed_private_data_restore:
        raise HTTPException(status_code=400, detail="Bitte bestätige separat, dass persönliche Angaben lokal in das DOCX eingesetzt werden sollen.")

    draft, source = _draft_and_source(db, draft_id)
    if data.restore_private_data:
        placeholders = export_placeholders(source, draft)
        try:
            mapping = placeholder_mapping(source, draft)
        except ValueError:
            raise HTTPException(status_code=409, detail="Die lokale Platzhalter-Zuordnung ist nicht eindeutig. Export mit persönlichen Daten wurde blockiert.") from None
        if any(item["placeholder"] not in mapping for item in placeholders):
            raise HTTPException(status_code=409, detail="Mindestens ein Platzhalter kann lokal nicht sicher zugeordnet werden. Export mit persönlichen Daten wurde blockiert.")

    try:
        cv_text = compose_cv_text(
            source, draft, data.accepted_suggestion_indices,
            restore_private_data=data.restore_private_data,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None

    content = render_cv_docx(cv_text, target_role=draft.target_role, source_title=source.title)
    safe_role = "-".join(re.sub(r"[^A-Za-z0-9_-]+", " ", draft.target_role).split()[:6]) or "Lebenslauf"
    filename = f"CareerOS_CV_{safe_role}.docx"
    return StreamingResponse(
        io.BytesIO(content),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"},
    )
