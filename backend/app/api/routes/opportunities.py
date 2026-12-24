import re
from statistics import mean
from urllib.parse import urlsplit, urlunsplit

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.db.session import get_db
from app.models.company import Company
from app.models.job import Job
from app.models.profile import CareerProfile
from app.schemas.opportunity import CompanyCreate, CompanyRead, JobCreate, JobRead

router = APIRouter(tags=["Unternehmen und Stellen"])


def normalize_company_name(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", name.casefold()).strip()


def normalize_url(url: str) -> str:
    parts = urlsplit(url)
    return urlunsplit((parts.scheme.casefold(), parts.netloc.casefold(), parts.path.rstrip("/"), parts.query, ""))


@router.get("/companies", response_model=list[CompanyRead])
def list_companies(db: Session = Depends(get_db)):
    return db.scalars(select(Company).order_by(Company.name)).all()


@router.post("/companies", response_model=CompanyRead, status_code=201)
def create_company(payload: CompanyCreate, response: Response, db: Session = Depends(get_db)):
    normalized = normalize_company_name(payload.name)
    existing = db.scalar(select(Company).where(Company.normalized_name == normalized))
    if existing:
        response.status_code = 200
        return existing
    company = Company(
        name=payload.name.strip(),
        normalized_name=normalized,
        website_url=str(payload.website_url) if payload.website_url else None,
        career_url=str(payload.career_url) if payload.career_url else None,
        industry=payload.industry,
        locations=payload.locations,
        description=payload.description,
        source_urls=[str(url) for url in payload.source_urls],
    )
    db.add(company)
    db.commit()
    db.refresh(company)
    return company


class JobRatingInput(BaseModel):
    ai_fit_score: int | None = Field(default=None, ge=1, le=10)
    user_rating: int | None = Field(default=None, ge=1, le=5)

@router.get("/jobs", response_model=list[JobRead])
def list_jobs(
    q: str | None = Query(default=None, max_length=200),
    min_ai_score: int | None = Query(default=None, ge=1, le=10),
    max_ai_score: int | None = Query(default=None, ge=1, le=10),
    min_user_rating: int | None = Query(default=None, ge=1, le=5),
    max_user_rating: int | None = Query(default=None, ge=1, le=5),
    sort_by: str = Query(default="weighted_fit", pattern="^(newest|ai_score|user_rating|weighted_fit)$"),
    db: Session = Depends(get_db),
):
    if min_ai_score is not None and max_ai_score is not None and min_ai_score > max_ai_score:
        raise HTTPException(status_code=422, detail="KI-Minimum darf nicht über dem KI-Maximum liegen.")
    if min_user_rating is not None and max_user_rating is not None and min_user_rating > max_user_rating:
        raise HTTPException(status_code=422, detail="Eigenes Minimum darf nicht über dem eigenen Maximum liegen.")
    statement = select(Job).options(joinedload(Job.company))
    if q:
        statement = statement.join(Company).where(Job.title.ilike(f"%{q}%") | Company.name.ilike(f"%{q}%"))
    if min_ai_score is not None:
        statement = statement.where(Job.ai_fit_score.is_not(None), Job.ai_fit_score >= min_ai_score)
    if max_ai_score is not None:
        statement = statement.where(Job.ai_fit_score.is_not(None), Job.ai_fit_score <= max_ai_score)
    if min_user_rating is not None:
        statement = statement.where(Job.user_rating.is_not(None), Job.user_rating >= min_user_rating)
    if max_user_rating is not None:
        statement = statement.where(Job.user_rating.is_not(None), Job.user_rating <= max_user_rating)
    if sort_by == "ai_score":
        statement = statement.order_by(Job.ai_fit_score.desc().nullslast(), Job.discovered_at.desc())
    elif sort_by == "user_rating":
        statement = statement.order_by(Job.user_rating.desc().nullslast(), Job.discovered_at.desc())
    else:
        statement = statement.order_by(Job.discovered_at.desc())
    jobs = db.scalars(statement).unique().all()
    profile = db.scalar(select(CareerProfile).order_by(CareerProfile.created_at).limit(1))
    saved_weights = (profile.preferences or {}).get("search_weights", {}) if profile else {}
    if not isinstance(saved_weights, dict):
        saved_weights = {}
    default_weights = {"ikigai": 5, "skills": 5, "culture": 4, "salary": 3, "location": 3, "work_model": 3, "industry": 4, "growth": 4}
    weights = {
        key: max(1, min(5, int(saved_weights.get(key, default)))) if isinstance(saved_weights.get(key, default), (int, float)) else default
        for key, default in default_weights.items()
    }
    weight_total = sum(weights.values())
    items = []
    for job in jobs:
        item = JobRead.model_validate(job).model_dump()
        scores = (job.ai_fit_details or {}).get("search_criterion_scores")
        if isinstance(scores, dict) and all(isinstance(scores.get(key), int) and not isinstance(scores.get(key), bool) for key in weights):
            weighted = sum(scores[key] * weights[key] for key in weights) / weight_total
            item["ranking_score"] = round(weighted * 20, 1)
        else:
            item["ranking_score"] = None
        item["rank"] = None
        items.append(item)
    if sort_by == "weighted_fit":
        items.sort(key=lambda item: (item["ranking_score"] is not None, item["ranking_score"] or 0, item["discovered_at"]), reverse=True)
        position = 0
        for item in items:
            if item["ranking_score"] is not None:
                position += 1
                item["rank"] = position
    return items

@router.get("/jobs/preferences/insights")
def job_preference_insights(db: Session = Depends(get_db)):
    """Compare AI-observed job criteria across high and low personal ratings."""
    rated = db.scalars(
        select(Job).where(Job.user_rating.is_not(None)).order_by(Job.discovered_at.desc()).limit(200)
    ).all()
    high = [job for job in rated if job.user_rating is not None and job.user_rating >= 4]
    low = [job for job in rated if job.user_rating is not None and job.user_rating <= 2]
    keys = ("ikigai", "skills", "culture", "salary", "location", "work_model", "industry", "growth")

    def valid_scores(job):
        scores = (job.ai_fit_details or {}).get("search_criterion_scores")
        if not isinstance(scores, dict):
            return None
        if any(not isinstance(scores.get(key), int) or isinstance(scores.get(key), bool) or not 1 <= scores[key] <= 5 for key in keys):
            return None
        return scores

    high_rows = [valid_scores(job) for job in high]
    low_rows = [valid_scores(job) for job in low]
    high_rows = [row for row in high_rows if row is not None]
    low_rows = [row for row in low_rows if row is not None]
    if len(high_rows) < 2 or len(low_rows) < 2:
        return {
            "ready": False,
            "high_rating_count": len(high_rows),
            "low_rating_count": len(low_rows),
            "message": "Für belastbare Präferenzmuster braucht CareerOS mindestens zwei KI-bewertete Stellen mit persönlicher Bewertung 4–5 und zwei mit Bewertung 1–2.",
            "insights": [],
            "suggested_weights": None,
        }
    insights = []
    suggested = {}
    for key in keys:
        high_average = mean(row[key] for row in high_rows)
        low_average = mean(row[key] for row in low_rows)
        delta = high_average - low_average
        weight = max(1, min(5, round(3 + delta)))
        suggested[key] = weight
        insights.append({
            "criterion": key,
            "high_rating_average": round(high_average, 2),
            "low_rating_average": round(low_average, 2),
            "difference": round(delta, 2),
            "suggested_weight": weight,
        })
    insights.sort(key=lambda item: item["difference"], reverse=True)
    return {
        "ready": True,
        "high_rating_count": len(high_rows),
        "low_rating_count": len(low_rows),
        "message": "Vorschlag aus deinen bisherigen Bewertungen. Die Gewichte werden erst nach deiner ausdrücklichen Übernahme geändert.",
        "insights": insights,
        "suggested_weights": suggested,
    }


@router.patch("/jobs/{job_id}/ratings", response_model=JobRead)
def update_job_ratings(job_id: str, payload: JobRatingInput, db: Session = Depends(get_db)):
    job = db.scalar(select(Job).options(joinedload(Job.company)).where(Job.id == job_id))
    if job is None:
        raise HTTPException(status_code=404, detail="Stelle nicht gefunden.")
    job.ai_fit_score = payload.ai_fit_score
    job.user_rating = payload.user_rating
    db.commit()
    return db.scalar(select(Job).options(joinedload(Job.company)).where(Job.id == job_id))
@router.post("/jobs/import", response_model=JobRead, status_code=201)
def import_job(payload: JobCreate, db: Session = Depends(get_db)):
    normalized_url = normalize_url(str(payload.original_url))
    existing = db.scalar(select(Job).where(Job.original_url == normalized_url))
    if existing:
        raise HTTPException(status_code=409, detail="Diese Stellenanzeige wurde bereits importiert.")

    normalized_name = normalize_company_name(payload.company_name)
    company = db.scalar(select(Company).where(Company.normalized_name == normalized_name))
    if company is None:
        company = Company(name=payload.company_name.strip(), normalized_name=normalized_name)
        db.add(company)
        db.flush()

    job = Job(
        company_id=company.id,
        title=payload.title.strip(),
        location=payload.location,
        employment_percent=payload.employment_percent,
        work_model=payload.work_model,
        description=payload.description,
        requirements=payload.requirements,
        responsibilities=payload.responsibilities,
        salary_text=payload.salary_text,
        original_url=normalized_url,
        source_name=payload.source_name,
        verification_status=payload.verification_status,
        source_language=payload.source_language,
    )
    db.add(job)
    db.commit()
    return db.scalar(select(Job).options(joinedload(Job.company)).where(Job.id == job.id))
