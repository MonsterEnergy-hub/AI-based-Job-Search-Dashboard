from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.profile import CareerProfile
from app.models.job import Job
from app.models.company import Company
from app.models.master_knowledge import MasterKnowledgeItem
from app.services.privacy import redact_personal_data
from app.services.master_knowledge import build_master_context, ensure_defaults
from app.models.search_prompt import SearchPrompt
from app.schemas.search_prompt import PromptGenerateInput, PromptSaveInput, SearchPromptRead
from app.services.master_prompts import DEFAULT_PROMPTS, MAX_PROMPT_CHARS
from app.services.prompt_generator import generate_all

router = APIRouter(prefix="/search-prompts", tags=["Suchprompt-Generator"])


@router.post("/generate", response_model=list[SearchPromptRead])
def generate_prompts(payload: PromptGenerateInput, db: Session = Depends(get_db)):
    profile = db.scalar(select(CareerProfile).order_by(CareerProfile.created_at).limit(1))
    if profile is None:
        raise HTTPException(status_code=409, detail="Bitte zuerst ein Karriereprofil erstellen.")
    if not profile.ai_reviewed_for_context:
        raise HTTPException(status_code=409, detail="Bitte prüfe und bestätige zuerst dein Karriereprofil unter Einstellungen → Master-Wissen.")
    previous = db.execute(select(Job, Company.name).join(Company, Job.company_id == Company.id).where(Job.user_rating.is_not(None) | Job.ai_fit_score.is_not(None)).order_by(Job.discovered_at.desc()).limit(15)).all()
    previous_ratings = [{
        "title": job.title, "company": company_name, "ai_fit_score": job.ai_fit_score,
        "user_rating": job.user_rating, "status": job.discovery_status,
        "criteria": (job.ai_fit_details or {}).get("search_criterion_scores", {}),
        "task_excerpt": (job.description or "")[:240],
    } for job, company_name in previous]
    ensure_defaults(db)
    master_context = build_master_context(db)
    try:
        generated = generate_all(profile, payload.platforms, payload.additional_instructions, previous_ratings, master_context)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    saved = []
    for item in generated:
        current_version = db.scalar(
            select(func.max(SearchPrompt.version)).where(
                SearchPrompt.profile_id == profile.id,
                SearchPrompt.platform == item["platform"],
            )
        ) or 0
        private_values: dict[str, list[str]] = {"name": [profile.full_name] if profile.full_name else []}
        for knowledge_item in db.scalars(select(MasterKnowledgeItem)).all():
            for category, values in (knowledge_item.private_values or {}).items():
                private_values.setdefault(category, []).extend(value for value in values if isinstance(value, str))
        safe_prompt = redact_personal_data(item["prompt_text"], personal_values=private_values)["redacted_text"]
        record = SearchPrompt(
            profile_id=profile.id,
            profile_version=profile.version,
            platform=item["platform"],
            version=current_version + 1,
            prompt_text=safe_prompt,
        )
        db.add(record)
        saved.append(record)
    db.commit()
    for record in saved:
        db.refresh(record)
    return saved


@router.post("", response_model=SearchPromptRead, status_code=201)
def save_edited_prompt(payload: PromptSaveInput, db: Session = Depends(get_db)):
    """Bearbeitete Fassung als neue Version speichern; frühere Versionen bleiben erhalten."""
    if payload.platform in DEFAULT_PROMPTS and len(payload.prompt_text) > MAX_PROMPT_CHARS:
        raise HTTPException(status_code=422, detail="Dieser Master-Prompt ist zu lang. Höchstens 6000 Zeichen, damit jede Anfrage sparsam bleibt.")
    profile = db.scalar(select(CareerProfile).order_by(CareerProfile.created_at).limit(1))
    if profile is None:
        raise HTTPException(status_code=409, detail="Bitte zuerst ein Karriereprofil erstellen.")
    current = db.scalar(select(func.max(SearchPrompt.version)).where(
        SearchPrompt.profile_id == profile.id, SearchPrompt.platform == payload.platform)) or 0
    record = SearchPrompt(profile_id=profile.id, profile_version=profile.version, platform=payload.platform,
                          version=current + 1, prompt_text=payload.prompt_text)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.get("/defaults")
def default_prompts():
    return DEFAULT_PROMPTS


@router.get("", response_model=list[SearchPromptRead])
def list_prompts(db: Session = Depends(get_db)):
    return db.scalars(select(SearchPrompt).order_by(SearchPrompt.created_at.desc()).limit(100)).all()
