from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.db.session import get_db
from app.models.application import Application, ApplicationEvent
from app.models.company import Company
from app.models.job import Job
from app.schemas.application import ApplicationCreate, ApplicationEventRead, ApplicationRead, ApplicationUpdate, FollowUpComplete
from app.services.follow_ups import is_follow_up_due

router = APIRouter(prefix="/applications", tags=["Bewerbungsmanagement"])


def advance_due_followups(db: Session) -> None:
    """Apply due one-week transitions when local data is read or changed."""
    now = datetime.now().astimezone()
    rows = db.scalars(select(Application).where(Application.status == "Im Rennen", Application.follow_up_anchor_at.is_not(None))).all()
    changed = False
    for application in rows:
        if application.follow_up_at is not None:
            due = application.follow_up_at.date() <= now.date()
        else:
            due = bool(application.follow_up_anchor_at and is_follow_up_due(application.follow_up_anchor_at, now.date()))
        if due:
            application.status = "Zu kontaktieren"
            application.follow_up_at = now
            application.updated_at = now
            db.add(ApplicationEvent(application_id=application.id, from_status="Im Rennen", to_status="Zu kontaktieren", note="Automatischer Wechsel eine Woche nach der Bewerbung; Follow-up erforderlich."))
            changed = True
    if changed:
        db.commit()


def _application_query():
    return select(Application).options(joinedload(Application.job).joinedload(Job.company))


@router.get("", response_model=list[ApplicationRead])
def list_applications(status: str | None = Query(default=None, max_length=40), q: str | None = Query(default=None, max_length=200), job_id: str | None = Query(default=None, max_length=36), db: Session = Depends(get_db)):
    advance_due_followups(db)
    statement = _application_query()
    if status:
        statement = statement.where(Application.status == status)
    if job_id:
        statement = statement.where(Application.job_id == job_id)
    if q:
        statement = statement.join(Application.job).join(Job.company).where(Job.title.ilike(f"%{q}%") | Company.name.ilike(f"%{q}%"))
    return db.scalars(statement.order_by(Application.updated_at.desc())).unique().all()


@router.post("", response_model=ApplicationRead, status_code=201)
def create_application(payload: ApplicationCreate, db: Session = Depends(get_db)):
    job = db.get(Job, payload.job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Stelle nicht gefunden.")
    if db.scalar(select(Application).where(Application.job_id == job.id)):
        raise HTTPException(status_code=409, detail="Für diese Stelle existiert bereits ein Eintrag.")
    now = datetime.now().astimezone()
    applied_at = payload.applied_at or (now if payload.status == "Im Rennen" else None)
    application = Application(job_id=job.id, status=payload.status, notes=payload.notes, contact_name=payload.contact_name, contact_role=payload.contact_role, contact_email=payload.contact_email, applied_at=applied_at, follow_up_at=payload.follow_up_at, follow_up_anchor_at=applied_at if payload.status == "Im Rennen" else None)
    db.add(application)
    db.flush()
    db.add(ApplicationEvent(application_id=application.id, from_status=None, to_status=application.status, note="Stelle manuell in die persönliche Verwaltung übernommen."))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Für diese Stelle existiert bereits ein Eintrag.") from None
    return db.scalar(_application_query().where(Application.id == application.id))


@router.patch("/{application_id}", response_model=ApplicationRead)
def update_application(application_id: str, payload: ApplicationUpdate, db: Session = Depends(get_db)):
    application = db.get(Application, application_id)
    if application is None:
        raise HTTPException(status_code=404, detail="Eintrag nicht gefunden.")
    changes = payload.model_dump(exclude_unset=True)
    event_note = changes.pop("event_note", None)
    new_status = changes.pop("status", application.status)
    now = datetime.now().astimezone()
    if new_status != application.status:
        db.add(ApplicationEvent(application_id=application.id, from_status=application.status, to_status=new_status, note=event_note or "Status manuell in CareerOS geändert."))
        application.status = new_status
        if new_status == "Im Rennen":
            if application.applied_at is None:
                application.applied_at = now
            application.follow_up_anchor_at = now
            application.follow_up_at = None
        elif new_status in {"Angebote", "Archiviert", "Speichern"}:
            application.follow_up_at = None
            application.follow_up_anchor_at = None
    if "follow_up_at" in changes:
        next_date = changes["follow_up_at"]
        application.follow_up_at = next_date
        if next_date is not None and application.status == "Im Rennen":
            application.follow_up_anchor_at = next_date
    for field, value in changes.items():
        setattr(application, field, value)
    application.updated_at = now
    db.commit()
    return db.scalar(_application_query().where(Application.id == application.id))


@router.post("/{application_id}/follow-up/complete", response_model=ApplicationRead)
def complete_follow_up(application_id: str, payload: FollowUpComplete, db: Session = Depends(get_db)):
    application = db.get(Application, application_id)
    if application is None:
        raise HTTPException(status_code=404, detail="Eintrag nicht gefunden.")
    if application.status != "Zu kontaktieren":
        raise HTTPException(status_code=409, detail="Nur fällige Follow-ups können abgeschlossen werden.")
    now = datetime.now().astimezone()
    db.add(ApplicationEvent(application_id=application.id, from_status="Zu kontaktieren", to_status="Im Rennen", note=payload.note or "Follow-up manuell als erledigt markiert."))
    application.status = "Im Rennen"
    application.last_follow_up_at = now
    application.follow_up_anchor_at = None
    application.follow_up_at = payload.next_follow_up_at
    # A manually chosen next date becomes the next follow-up anchor; no date means no automatic reminder.
    if payload.next_follow_up_at:
        application.follow_up_anchor_at = payload.next_follow_up_at
    application.updated_at = now
    db.commit()
    return db.scalar(_application_query().where(Application.id == application.id))


@router.get("/tasks", response_model=list[ApplicationRead])
def list_follow_up_tasks(db: Session = Depends(get_db)):
    advance_due_followups(db)
    return db.scalars(_application_query().where(Application.status == "Zu kontaktieren").order_by(Application.follow_up_at.asc().nullsfirst())).unique().all()


@router.get("/{application_id}/events", response_model=list[ApplicationEventRead])
def list_application_events(application_id: str, db: Session = Depends(get_db)):
    if db.get(Application, application_id) is None:
        raise HTTPException(status_code=404, detail="Bewerbung nicht gefunden.")
    return db.scalars(select(ApplicationEvent).where(ApplicationEvent.application_id == application_id).order_by(ApplicationEvent.created_at, ApplicationEvent.id)).all()
