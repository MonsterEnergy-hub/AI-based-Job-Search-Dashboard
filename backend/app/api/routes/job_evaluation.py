"""Explicitly approved AI evaluation of a locally stored job."""
from __future__ import annotations

import hashlib
import json
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select, update
from sqlalchemy.orm import Session, joinedload

from app.db.session import get_db
from app.models.job import Job
from app.models.job_evaluation_consent import JobEvaluationConsent
from app.models.master_knowledge import MasterKnowledgeItem
from app.models.profile import CareerProfile
from app.services.job_evaluation import evaluate_with_provider, payload_digest
from app.services.master_knowledge import build_master_context, ensure_defaults
from app.services.privacy import redact_personal_data, require_reviewed_redacted_text
from app.services.ai_usage import record_usage

router = APIRouter(prefix="/jobs", tags=["KI-Stellenbewertung"])


class EvaluationPreviewInput(BaseModel):
    provider: str = Field(pattern="^(openai|anthropic|gemini|claude_code)$")
    model: str = Field(min_length=1, max_length=120)
    manual_private_values: list[str] = Field(default_factory=list, max_length=30)

    @field_validator("manual_private_values")
    @classmethod
    def validate_manual_private_values(cls, values: list[str]) -> list[str]:
        cleaned = list(dict.fromkeys(value.strip() for value in values if value.strip()))
        if any(len(value) > 200 for value in cleaned):
            raise ValueError("Jede zusätzliche private Angabe darf maximal 200 Zeichen lang sein.")
        return cleaned


class EvaluationRunInput(EvaluationPreviewInput):
    review_token: str = Field(min_length=40, max_length=100)
    confirmed_by_user: bool


def _private_values(db: Session, manual_values: list[str] | None = None) -> dict[str, list[str]]:
    values: dict[str, list[str]] = {}
    profile = db.scalar(select(CareerProfile).order_by(CareerProfile.created_at).limit(1))
    if profile and profile.full_name:
        values.setdefault("name", []).append(profile.full_name)
    # Include private values from every local knowledge item, even inactive ones.
    for item in db.scalars(select(MasterKnowledgeItem)).all():
        for category, entries in (item.private_values or {}).items():
            values.setdefault(category, []).extend(v for v in entries if isinstance(v, str) and v.strip())
    if manual_values:
        values.setdefault("manual_personal", []).extend(manual_values)
    return {category: list(dict.fromkeys(entries)) for category, entries in values.items()}


def _build_payload(db: Session, job: Job, manual_values: list[str] | None = None) -> tuple[dict, list[dict], bool, bool]:
    ensure_defaults(db)
    retrieval_query = " ".join(filter(None, [job.title, job.company.name if job.company else "", job.description, " ".join(job.requirements or []), " ".join(job.responsibilities or [])]))
    context = build_master_context(db, query=retrieval_query)
    profile = db.scalar(select(CareerProfile).order_by(CareerProfile.created_at).limit(1))
    profile_review_required = bool(profile and not profile.ai_reviewed_for_context)
    career_context_required = not bool(context.get("profile") or context.get("knowledge"))
    previous_feedback = db.scalars(
        select(Job)
        .options(joinedload(Job.company))
        .where(Job.id != job.id, Job.user_rating.is_not(None))
        .order_by(Job.discovered_at.desc())
        .limit(30)
    ).unique().all()
    raw = {
        "previous_job_feedback": [
            {
                "position": previous.title,
                "company": previous.company.name if previous.company else "",
                "personal_rating_1_to_5": previous.user_rating,
                "ai_fit_score_1_to_10": previous.ai_fit_score,
                "company_fit_score_1_to_5": (previous.ai_fit_details or {}).get("company_fit_score"),
                "job_fit_score_1_to_5": (previous.ai_fit_details or {}).get("job_fit_score"),
                "ikigai_fit_score_1_to_5": (previous.ai_fit_details or {}).get("ikigai_fit_score"),
            }
            for previous in previous_feedback
        ],
        "feedback_instruction": "Nutze frühere persönliche Bewertungen nur als Präferenzsignal, nicht als objektive Wahrheit. Ändere keine früheren Bewertungen.",
        "company_profile": {
            "name": job.company.name if job.company else "",
            "industry": job.company.industry if job.company else None,
            "locations": job.company.locations if job.company else [],
            "description": job.company.description if job.company else None,
            "website_url": job.company.website_url if job.company else None,
            "career_url": job.company.career_url if job.company else None,
        },
        "job": {
            "title": job.title,
            "company": job.company.name if job.company else "",
            "location": job.location,
            "employment_percent": job.employment_percent,
            "work_model": job.work_model,
            "description": job.description,
            "requirements": job.requirements or [],
            "responsibilities": job.responsibilities or [],
            "salary_text": job.salary_text,
            "source_language": job.source_language,
        },
        "career_master_context": context,
        "rating_policy": {
            "overall_ai_fit_score_scale": "1-10",
            "company_fit_score_scale": "1-5",
            "job_fit_score_scale": "1-5",
            "ikigai_fit_score_scale": "1-5",
            "personal_user_rating_is_separate": True,
            "do_not_infer_unstated_preferences": True,
        },
    }
    serialized = json.dumps(raw, ensure_ascii=False, sort_keys=True)
    if len(serialized) > 100_000:
        raise HTTPException(status_code=413, detail="Die Stellen- und Master-Wissensdaten sind für eine einzelne KI-Bewertung zu umfangreich. Bitte reduziere den Stellenbeschreibungstext oder die freigegebenen Wissensquellen.")
    known_private_values = _private_values(db, manual_values)
    scan = redact_personal_data(serialized, personal_values=known_private_values)
    try:
        require_reviewed_redacted_text(
            scan["redacted_text"], confirmed_by_user=True, personal_values=known_private_values
        )
    except ValueError:
        raise HTTPException(status_code=422, detail="Datenschutzprüfung fehlgeschlagen. Die KI-Bewertung bleibt gesperrt.") from None
    return json.loads(scan["redacted_text"]), scan["findings"], profile_review_required, career_context_required


@router.post("/{job_id}/ai-evaluation/preview")
def preview_job_evaluation(job_id: str, payload: EvaluationPreviewInput, db: Session = Depends(get_db)):
    job = db.scalar(select(Job).options(joinedload(Job.company)).where(Job.id == job_id))
    if job is None:
        raise HTTPException(status_code=404, detail="Stelle nicht gefunden.")
    safe_payload, findings, profile_review_required, career_context_required = _build_payload(db, job, payload.manual_private_values)
    digest = payload_digest({"provider": payload.provider, "model": payload.model, "payload": safe_payload})
    review_token = None
    if not profile_review_required and not career_context_required:
        review_token = secrets.token_urlsafe(36)
        db.add(JobEvaluationConsent(
            job_id=job.id,
            token_hash=hashlib.sha256(review_token.encode("utf-8")).hexdigest(),
            review_digest=digest,
            provider=payload.provider,
            model=payload.model,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=15),
        ))
        db.commit()
    return {
        "payload": safe_payload,
        "findings": findings,
        "review_digest": digest,
        "review_token": review_token,
        "profile_review_required": profile_review_required,
        "career_context_required": career_context_required,
        "provider": payload.provider,
        "model": payload.model,
        "requires_manual_confirmation": True,
        "notice": "Nur diese redigierte Vorschau wird an den gewählten KI-Anbieter übertragen. Zusätzliche private Angaben werden ausschliesslich lokal zum Redigieren verwendet. Die persönliche Bewertung bleibt unverändert. Die Freigabe ist einmalig und 15 Minuten gültig. Anbieter können stabile Prompt-Präfixe nach ihren eigenen Cache- und Aufbewahrungsregeln zwischenspeichern.",
    }


@router.post("/{job_id}/ai-evaluation")
async def evaluate_job(job_id: str, payload: EvaluationRunInput, db: Session = Depends(get_db)):
    if not payload.confirmed_by_user:
        raise HTTPException(status_code=400, detail="Bitte bestätige zuerst die manuelle Prüfung der redigierten Daten.")
    job = db.scalar(select(Job).options(joinedload(Job.company)).where(Job.id == job_id))
    if job is None:
        raise HTTPException(status_code=404, detail="Stelle nicht gefunden.")
    safe_payload, _, profile_review_required, career_context_required = _build_payload(db, job, payload.manual_private_values)
    if profile_review_required:
        raise HTTPException(status_code=409, detail="Bitte prüfe und bestätige zuerst dein Karriereprofil im Bereich Master-Wissen.")
    if career_context_required:
        raise HTTPException(status_code=409, detail="Bitte erstelle dein Karriereprofil oder gib mindestens eine Wissensquelle im Bereich Master-Wissen frei.")
    current_digest = payload_digest({"provider": payload.provider, "model": payload.model, "payload": safe_payload})
    token_hash = hashlib.sha256(payload.review_token.encode("utf-8")).hexdigest()
    consent = db.scalar(select(JobEvaluationConsent).where(
        JobEvaluationConsent.job_id == job.id,
        JobEvaluationConsent.token_hash == token_hash,
        JobEvaluationConsent.provider == payload.provider,
        JobEvaluationConsent.model == payload.model,
    ))
    if consent is None or consent.review_digest != current_digest:
        raise HTTPException(status_code=409, detail="Die Freigabe passt nicht mehr zu diesen Daten. Bitte Vorschau erneut prüfen.")
    now = datetime.now(timezone.utc)
    expires_at = consent.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= now:
        raise HTTPException(status_code=409, detail="Diese Freigabe ist abgelaufen. Bitte Vorschau erneut erstellen.")
    consumed = db.execute(
        update(JobEvaluationConsent)
        .where(
            JobEvaluationConsent.id == consent.id,
            JobEvaluationConsent.used_at.is_(None),
        )
        .values(used_at=now)
        .execution_options(synchronize_session=False)
    )
    if consumed.rowcount != 1:
        db.rollback()
        raise HTTPException(status_code=409, detail="Diese Freigabe wurde bereits verwendet oder ist abgelaufen. Bitte Vorschau erneut erstellen.")
    db.commit()
    try:
        require_reviewed_redacted_text(
            json.dumps(safe_payload, ensure_ascii=False),
            confirmed_by_user=True,
            personal_values=_private_values(db, payload.manual_private_values),
        )
        result = await evaluate_with_provider(payload.provider, payload.model, safe_payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None
    record_usage(db, "job_evaluation", payload.provider, payload.model, result.get("_usage"))
    job.ai_fit_score = result["score"]
    job.ai_fit_rationale = result["rationale"]
    job.ai_fit_details = {key: result[key] for key in ("company_fit_score", "job_fit_score", "ikigai_fit_score", "search_criterion_scores", "company_fit_rationale", "job_fit_rationale", "ikigai_fit_rationale", "strengths", "gaps", "risks", "evidence", "unknowns", "recommendation", "confidence")}
    job.ai_fit_provider = payload.provider
    job.ai_fit_model = payload.model
    job.ai_fit_evaluated_at = datetime.now(timezone.utc)
    db.commit()
    return {
        "job_id": job.id,
        "ai_fit_score": job.ai_fit_score,
        "ai_fit_rationale": job.ai_fit_rationale,
        "ai_fit_details": job.ai_fit_details,
        "ai_fit_provider": job.ai_fit_provider,
        "ai_fit_model": job.ai_fit_model,
        "ai_fit_evaluated_at": job.ai_fit_evaluated_at,
        "user_rating": job.user_rating,
    }
