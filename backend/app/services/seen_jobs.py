"""Erkennt bereits gezeigte Inserate, ohne Firmen oder Jobtitel als Ganzes zu sperren."""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.job import Job

SAME_AD_DAYS = 60
PROMPT_LIMIT = 25
_GENDER = re.compile(r"\(\s*(?:[mwfdxai](?:\s*[/|,]\s*[mwfdxai])+|all genders?|a|gn)\s*\)", re.IGNORECASE)


def title_key(title: str) -> str:
    return re.sub(r"[\W_]+", " ", _GENDER.sub(" ", title or "").casefold()).strip()


def _place(value: str | None) -> str:
    return re.sub(r"[\W_]+", " ", (value or "").split(",")[0].casefold()).strip()


def without_tracking(url: str) -> str:
    """Von KI-Chats angehängte Zählparameter (utm_…) entfernen, damit dasselbe Inserat erkannt wird."""
    parts = urlsplit(url)
    query = urlencode([(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if not k.lower().startswith("utm_")])
    return urlunsplit((parts.scheme, parts.netloc, parts.path, query, parts.fragment))


def slug(title: str) -> str:
    return title_key(title).replace(" ", "-")[:80]


def find_same_ad(db: Session, *, url: str, title: str, company_id: str | None, location: str | None) -> Job | None:
    """Gleiches Inserat heisst: gleiche Adresse und gleicher Titel, oder gleiche Firma, gleicher Titel
    und gleicher Ort innerhalb von 60 Tagen. Fehlt der Ort, gilt die Stelle als neu."""
    key = title_key(title)
    for job in db.scalars(select(Job).where(Job.original_url.in_([url, f"{url}#{slug(title)}"]))).all():
        if title_key(job.title) == key:
            return job
    if not company_id or not _place(location):
        return None
    since = datetime.now(timezone.utc) - timedelta(days=SAME_AD_DAYS)
    for job in db.scalars(select(Job).where(Job.company_id == company_id, Job.discovered_at >= since)).all():
        if title_key(job.title) == key and _place(job.location) == _place(location):
            return job
    return None


def seen_for_prompt(db: Session) -> list[str]:
    """Kurze Liste der zuletzt gezeigten Inserate, damit die Suche dafür keine Treffer verbraucht."""
    since = datetime.now(timezone.utc) - timedelta(days=SAME_AD_DAYS)
    jobs = db.scalars(select(Job).options(joinedload(Job.company)).where(Job.discovered_at >= since)
                      .order_by(Job.discovered_at.desc()).limit(PROMPT_LIMIT)).unique().all()
    return [" | ".join((job.title[:80], job.company.name[:60], (job.location or "Ort unbekannt")[:40])) for job in jobs]
