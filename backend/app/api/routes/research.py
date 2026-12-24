from datetime import datetime
from urllib.parse import urlsplit, urlunsplit

import httpx
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.access_log import SourceAccessLog
from app.models.company import Company
from app.models.job import Job
from app.schemas.research import ATSImportInput, ATSImportResult, AccessLogRead
from app.services.ats_sources import fetch_public_jobs, identify_source

router = APIRouter(prefix="/research", tags=["Stellenrecherche"])


def _normal_name(name: str) -> str:
    return " ".join("".join(ch.lower() if ch.isalnum() else " " for ch in name).split())


def _normal_url(url: str) -> str:
    parts = urlsplit(url)
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip("/"), parts.query, ""))


@router.post("/ats/import", response_model=ATSImportResult)
def import_public_ats(payload: ATSImportInput, db: Session = Depends(get_db)):
    career_url = str(payload.career_url)
    try:
        source, _ = identify_source(career_url)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    try:
        source, jobs, http_status = fetch_public_jobs(career_url)
    except (ValueError, httpx.HTTPError) as exc:
        log = SourceAccessLog(
            source_type=source, requested_url=career_url, status="Nicht erreichbar",
            message=str(exc), jobs_found=0, jobs_imported=0,
        )
        db.add(log)
        db.commit()
        db.refresh(log)
        return ATSImportResult(source_type=source, status="Nicht erreichbar", jobs_found=0, jobs_imported=0, jobs_skipped=0, message="Die Quelle konnte nicht gelesen werden. Es wurde kein Zugriffsschutz umgangen.", log_id=log.id)

    if http_status in (401, 403, 407, 429):
        status = "Zugriff eingeschränkt"
        message = f"Die Quelle antwortete mit HTTP {http_status}. Bitte manuell im Browser prüfen; kein automatischer Umgehungsversuch."
        jobs = []
    elif http_status != 200:
        status = "Nicht erreichbar"
        message = f"Die Quelle antwortete mit HTTP {http_status}."
        jobs = []
    else:
        status = "Erfolgreich"
        message = f"{len(jobs)} öffentliche Stellen aus dem ATS-Feed gelesen."

    normalized_name = _normal_name(payload.company_name)
    company = db.scalar(select(Company).where(Company.normalized_name == normalized_name))
    if company is None:
        company = Company(name=payload.company_name.strip(), normalized_name=normalized_name, career_url=career_url, source_urls=[career_url])
        db.add(company)
        db.flush()
    elif career_url not in (company.source_urls or []):
        company.source_urls = [*(company.source_urls or []), career_url]
        if not company.career_url:
            company.career_url = career_url

    imported = 0
    skipped = 0
    for item in jobs:
        url = _normal_url(item["url"])
        if db.scalar(select(Job.id).where(Job.original_url == url)):
            skipped += 1
            continue
        published_at = None
        if item.get("published_at"):
            try:
                published_at = datetime.fromisoformat(str(item["published_at"]).replace("Z", "+00:00"))
            except ValueError:
                published_at = None
        db.add(Job(
            company_id=company.id,
            title=item["title"],
            location=item.get("location"),
            employment_percent=item.get("employment_percent"),
            work_model=item.get("work_model"),
            description=item.get("description"),
            original_url=url,
            source_name=source,
            verification_status="Teilweise verifiziert",
            published_at=published_at,
        ))
        imported += 1

    log = SourceAccessLog(
        source_type=source, requested_url=career_url, status=status,
        http_status=http_status, jobs_found=len(jobs), jobs_imported=imported,
        message=message,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return ATSImportResult(
        source_type=source, status=status, jobs_found=len(jobs),
        jobs_imported=imported, jobs_skipped=skipped, message=message, log_id=log.id,
    )


@router.get("/logs", response_model=list[AccessLogRead])
def list_access_logs(db: Session = Depends(get_db)):
    return db.scalars(select(SourceAccessLog).order_by(SourceAccessLog.created_at.desc()).limit(100)).all()
