"""Provider-backed dashboard assistant chat; profile data is never attached implicitly."""
from __future__ import annotations

import asyncio
import re
from time import perf_counter
from typing import Literal
from uuid import uuid4
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field, field_validator, model_validator
import httpx
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services import search_memory
from app.services import claude_code, codex
from app.services.ai_orchestrator import bounded_post, prepare_ai_prompt, response_text
from app.services.ai_providers import PROVIDERS, get_api_key
from app.services.ai_usage import normalize_usage, record_usage
from app.api.routes.opportunities import normalize_company_name, normalize_url
from app.models.assistant_conversation import AssistantConversation
from app.models.company import Company
from app.models.job import Job
from app.models.profile import CareerProfile
from app.services.dashboard_chat import SEARCH_PROMPT, approval_digest, compact_context, master_instructions, parse_found_jobs, private_values, search_context, version_b_export, related_terms, search_range, search_terms
from app.services.master_knowledge import _sanitize
from app.services.master_prompts import active_prompt
from app.services.seen_jobs import find_same_ad, seen_for_prompt, slug, without_tracking
from sqlalchemy import select


def _compact_history_summary(existing: str, archived: list[dict]) -> str:
    """Create a bounded, local extractive summary without another provider call."""
    lines = [existing.strip()] if existing.strip() else []
    for item in archived[-12:]:
        role = "Du" if item.get("role") == "user" else "CareerOS"
        content = re.sub(r"\s+", " ", str(item.get("content") or "")).strip()
        if content:
            lines.append(f"{role}: {content[:260]}")
    return "\n".join(dict.fromkeys(lines))[-2400:]


def _markdown_escape(value: str) -> str:
    return value.replace("\r", "").strip()


router = APIRouter(prefix="/assistant", tags=["KI-Assistent"])
MODEL_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,119}$")


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=8000)


class ChatInput(BaseModel):
    provider: Literal["openai", "anthropic", "gemini", "claude_code", "codex"]
    model: str = Field(min_length=1, max_length=120)
    messages: list[ChatMessage] = Field(min_length=1, max_length=20)
    conversation_id: str | None = Field(default=None, max_length=36)
    # Kennung der im Dashboard geprüften Profil-Kurzfassung; ohne sie wird kein Profil gesendet.
    context_digest: str | None = Field(default=None, max_length=64)

    @field_validator("messages")
    @classmethod
    def validate_messages(cls, messages: list[ChatMessage]) -> list[ChatMessage]:
        if messages[-1].role != "user":
            raise ValueError("Die letzte Chatnachricht muss eine Nutzernachricht sein.")
        if sum(len(message.content) for message in messages) > 24_000:
            raise ValueError("Der Chatverlauf ist zu umfangreich. Bitte starte einen neuen Gesprächsabschnitt.")
        return messages


def _approved_context(db: Session, digest: str) -> dict:
    """Nur exakt die Fassung verwenden, die der Nutzer gesehen und freigegeben hat."""
    context = compact_context(db)
    if context is None:
        raise HTTPException(status_code=409, detail="Bitte gib zuerst dein Karriereprofil unter Einstellungen → Master-Wissen frei.")
    if approval_digest(context) != digest:
        raise HTTPException(status_code=409, detail="Dein Profil hat sich geändert. Bitte prüfe die Kurzfassung erneut.")
    return context


@router.get("/context")
def preview_context(db: Session = Depends(get_db)):
    context = compact_context(db)
    if context is None:
        return {"available": False, "context": None, "digest": None}
    return {"available": True, "context": context, "digest": approval_digest(context)}


@router.get("/version-b-export")
def export_for_version_b(db: Session = Depends(get_db)):
    data = version_b_export(db, db.scalar(select(CareerProfile).order_by(CareerProfile.created_at).limit(1)))
    if data is None:
        raise HTTPException(status_code=409, detail="Bitte gib zuerst dein Karriereprofil unter Einstellungen → Master-Wissen frei.")
    return data


def _store_found(db: Session, found: list[dict], *, source: str, provider: str | None, model: str | None) -> tuple[list[str], int]:
    """Treffer speichern; bereits gezeigte Inserate werden nicht erneut angelegt."""
    now = datetime.now(timezone.utc)
    ids: list[str] = []
    known: set[str] = set()
    for item in found:
        url = normalize_url(without_tracking(item["url"]))
        name = normalize_company_name(item["company"])
        company = db.scalar(select(Company).where(Company.normalized_name == name))
        job = find_same_ad(db, url=url, title=item["title"], company_id=company.id if company else None, location=item["location"])
        if job is None:
            # Sammelseiten zeigen mehrere Stellen unter derselben Adresse.
            if db.scalar(select(Job.id).where(Job.original_url == url)):
                url = f"{url}#{slug(item['title'])}"
            if company is None:
                company = Company(name=item["company"], normalized_name=name)
                db.add(company)
            company.description = company.description or item["company_summary"]
            db.flush()
            job = Job(
                company_id=company.id, title=item["title"], location=item["location"], description=item["job_summary"],
                employment_percent=item["employment_percent"], work_model=item["work_model"], original_url=url,
                source_name=f"{source} · {item['host']}"[:200], verification_status="Unverifiziert",
                ai_fit_score=item["score"], ai_fit_rationale=item["reason"], ai_fit_provider=provider,
                ai_fit_model=model, ai_fit_evaluated_at=now if item["score"] else None,
            )
            db.add(job)
            db.flush()
            ids.append(job.id)
        elif job.id not in ids:
            known.add(job.id)
    db.commit()
    return ids, len(known)


def _search_summary(db: Session, ids: list[str], known: int, hidden: int, note: str) -> str:
    """Kurze Trefferliste für den Chat, damit Rückfragen sich darauf beziehen können."""
    lines = ["Neu gefunden:" if ids else "Keine neuen Stellen gefunden."]
    for job in (db.get(Job, job_id) for job_id in ids):
        lines.append(f"- **{job.title}**, {job.company.name}, {job.location or 'Ort unbekannt'} · {f'Score {job.ai_fit_score}/10' if job.ai_fit_score else 'von der Firmenseite, noch ohne Score'} · {job.original_url}")
    if hidden:
        lines.append(f"{hidden} ausserhalb deines Score-Bereichs, eingeklappt.")
    if known:
        lines.append(f"{known} bereits gezeigte ausgeblendet.")
    return "\n".join(lines + ([note] if note else []))


def _remember(conversation: AssistantConversation, question: str, answer: str, provider: str, model: str) -> None:
    stored = list(conversation.messages) if isinstance(conversation.messages, list) else []
    stored += [{"role": "user", "content": question}, {"role": "assistant", "content": answer}]
    conversation.summary = _compact_history_summary(conversation.summary or "", stored[:-10])
    conversation.messages = stored[-200:]
    conversation.provider, conversation.model = provider, model
    conversation.updated_at = datetime.now(timezone.utc)
    if conversation.title == "Neuer Chat":
        conversation.title = question[:72].strip()


class SearchRange(BaseModel):
    score_min: int = Field(ge=1, le=10)
    score_max: int = Field(ge=1, le=10)
    rating_min: int = Field(ge=1, le=5)
    rating_max: int = Field(ge=1, le=5)

    @model_validator(mode="after")
    def ordered(self):
        if self.score_min > self.score_max or self.rating_min > self.rating_max:
            raise ValueError("«Von» darf nicht grösser sein als «bis».")
        return self


def _profile(db: Session) -> CareerProfile | None:
    return db.scalar(select(CareerProfile).order_by(CareerProfile.created_at).limit(1))


@router.get("/search-range")
def get_search_range(db: Session = Depends(get_db)):
    return search_range(_profile(db))


@router.put("/search-range")
def save_search_range(data: SearchRange, db: Session = Depends(get_db)):
    profile = _profile(db)
    if profile is None:
        raise HTTPException(status_code=409, detail="Bitte zuerst ein Karriereprofil erstellen.")
    profile.preferences = {**(profile.preferences or {}), "search_range": data.model_dump()}
    db.commit()
    return data


class JobSearchInput(BaseModel):
    provider: Literal["claude_code", "codex"] = "claude_code"
    query: str = Field(min_length=3, max_length=600)
    model: str = Field(default="sonnet", max_length=120)
    context_digest: str = Field(min_length=64, max_length=64)
    conversation_id: str | None = Field(default=None, max_length=36)


@router.post("/job-search")
async def search_jobs(data: JobSearchInput, db: Session = Depends(get_db)):
    """Websuche über das Claude- oder ChatGPT-Abo; Treffer bleiben unverifiziert und ohne Kategorie."""
    context = _approved_context(db, data.context_digest)
    conversation = db.get(AssistantConversation, data.conversation_id) if data.conversation_id else None
    if data.conversation_id and conversation is None:
        raise HTTPException(status_code=404, detail="Chatverlauf nicht gefunden.")
    bounds = search_range(_profile(db))
    summary_context = search_context(context)
    summary_context["bewertete_stellen"] = [
        row for row in summary_context["bewertete_stellen"]
        if bounds["rating_min"] <= (row.get("persoenlich_1_5") or 0) <= bounds["rating_max"]]
    memory = search_memory.load(_profile(db))
    payload = _sanitize({"suchauftrag": data.query, **search_memory.for_prompt(memory), "profil_kurzfassung": summary_context,
                         "bereich": {"score": f"{bounds['score_min']} bis {bounds['score_max']} von 10",
                                     "vorbild_bewertungen": f"{bounds['rating_min']} bis {bounds['rating_max']} von 5"},
                         "master_prompt": active_prompt(db, "search"), "bereits_gezeigt": seen_for_prompt(db)}, private_values(db))
    try:
        system, user, full_prompt, _ = prepare_ai_prompt("job_evaluation", SEARCH_PROMPT + master_instructions(db, with_roles=False), payload)
        started = perf_counter()
        connector = codex if data.provider == "codex" else claude_code
        response = await connector.complete(system, user, data.model, tools=("WebSearch",), timeout=420)
        found, note = parse_found_jobs(response_text(data.provider, response))
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None
    now = datetime.now(timezone.utc)
    record_usage(db, "job_search", data.provider, data.model,
                 normalize_usage(data.provider, response, full_prompt, int((perf_counter() - started) * 1000)))
    raw = response_text(data.provider, response)
    profile = _profile(db)
    memory = search_memory.update(memory, raw)
    terms = related_terms(raw)
    if profile is not None:
        preferences = {**(profile.preferences or {}), "search_memory": memory}
        if terms:
            preferences["related_terms"] = terms
        profile.preferences = preferences
    inside = [item for item in found if bounds["score_min"] <= item["score"] <= bounds["score_max"]]
    outside = [item for item in found if item not in inside]
    ids, known = _store_found(db, inside, source="ChatGPT-Websuche" if data.provider == "codex" else "Claude-Websuche",
                              provider=data.provider, model=data.model)
    # Auch Treffer ausserhalb des Bereichs speichern, damit sie nicht nochmals gesucht werden.
    hidden_ids, hidden_known = _store_found(db, outside, source="Websuche", provider=data.provider, model=data.model)
    shown = search_terms(profile)
    direct = await asyncio.to_thread(search_memory.employer_jobs, db, memory, shown["terms"], shown["location"])
    direct_ids, direct_known = _store_found(db, direct, source="Firmenseite", provider=None, model=None)
    ids += direct_ids
    known += hidden_known + direct_known
    summary = _search_summary(db, ids, known, len(hidden_ids), note)
    if conversation is not None:
        _remember(conversation, f"Stellensuche: {data.query}", summary, data.provider, data.model)
        db.commit()
    return {"job_ids": ids, "hidden_ids": hidden_ids, "new": len(ids), "known": known, "note": note, "summary": summary}


@router.post("/chat")
async def assistant_chat(data: ChatInput, db: Session = Depends(get_db)):
    if not MODEL_ID.fullmatch(data.model):
        raise HTTPException(status_code=422, detail="Ungültige Modellkennung.")
    key = get_api_key(data.provider)
    if data.provider not in ("claude_code", "codex") and not key:
        raise HTTPException(status_code=409, detail="Für diesen KI-Anbieter ist kein lokaler API-Schlüssel hinterlegt.")
    system_prompt = (
        "Du bist der CareerOS-Karriereassistent. Antworte auf Deutsch (Schweizer Hochdeutsch), "
        "klar, konstruktiv und konkret. Hilf bei beruflicher Orientierung, Stellensuche, "
        "Bewerbungsstrategie und Entscheidungsfindung. Erfinde keine persönlichen Fakten oder "
        "Marktdaten. Stelle gezielte Rückfragen, wenn wichtige Angaben fehlen. Weise darauf hin, "
        "wenn eine Aussage eine Hypothese statt einer belegten Tatsache ist. Verwende ausschliesslich "
        "den nachfolgenden Chatverlauf und, falls vorhanden, die freigegebene Profil-Kurzfassung."
    ) + master_instructions(db)
    approved_context = _approved_context(db, data.context_digest) if data.context_digest else None
    scope = "chat_messages_and_approved_profile" if approved_context else "user_supplied_chat_messages_only"
    conversation = None
    if data.conversation_id:
        conversation = db.get(AssistantConversation, data.conversation_id)
        if conversation is None:
            raise HTTPException(status_code=404, detail="Chatverlauf nicht gefunden.")
        stored = conversation.messages if isinstance(conversation.messages, list) else []
        messages_for_ai = (stored + [{"role": data.messages[-1].role, "content": data.messages[-1].content}])[-10:]
    else:
        messages_for_ai = [{"role": item.role, "content": item.content} for item in data.messages][-10:]
    messages = messages_for_ai
    payload = {"conversation": messages, "conversation_summary": conversation.summary if conversation else "", "context_scope": scope}
    if approved_context:
        payload["profil_kurzfassung"] = approved_context
    payload = _sanitize(payload, private_values(db))
    try:
        system, user, full_prompt, _ = prepare_ai_prompt("job_evaluation", system_prompt, payload)
    except ValueError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from None

    url, headers, body = "", {}, {}
    if data.provider == "openai":
        url = "https://api.openai.com/v1/chat/completions"
        headers = {"Authorization": f"Bearer {key}"}
        body = {"model": data.model, "temperature": 0.3,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    elif data.provider == "anthropic":
        url = "https://api.anthropic.com/v1/messages"
        headers = {"x-api-key": key, "anthropic-version": "2023-06-01"}
        body = {"model": data.model, "max_tokens": 2500, "temperature": 0.3,
                "system": system, "messages": [{"role": "user", "content": user}]}
    elif data.provider == "gemini":
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{data.model}:generateContent"
        headers = {"x-goog-api-key": key}
        body = {"generationConfig": {"temperature": 0.3},
                "systemInstruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": user}]}]}

    try:
        if data.provider == "claude_code":
            response = await claude_code.complete(system, user, data.model)
        elif data.provider == "codex":
            response = await codex.complete(system, user, data.model)
        else:
            response = await bounded_post(url, headers, body)
        answer = response_text(data.provider, response)
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None
    except httpx.HTTPError:
        raise HTTPException(status_code=502, detail="Der KI-Anbieter ist momentan nicht erreichbar.") from None
    if not isinstance(answer, str) or not answer.strip() or len(answer) > 20_000:
        raise HTTPException(status_code=502, detail="Der KI-Anbieter hat keine gültige Chatantwort geliefert.")
    usage = normalize_usage(data.provider, response, full_prompt, 0)
    record_usage(db, "assistant_chat", data.provider, data.model, usage)
    if conversation is not None:
        stored = conversation.messages if isinstance(conversation.messages, list) else []
        stored.append({"role": data.messages[-1].role, "content": data.messages[-1].content})
        stored.append({"role": "assistant", "content": answer.strip()})
        conversation.summary = _compact_history_summary(conversation.summary or "", stored[:-10])
        conversation.messages = stored[-200:]
        conversation.provider = data.provider
        conversation.model = data.model
        conversation.updated_at = datetime.now(timezone.utc)
        if conversation.title == "Neuer Chat" and data.messages:
            conversation.title = data.messages[-1].content[:72].strip()
    db.commit()
    return {"answer": answer.strip(), "provider": data.provider, "model": data.model,
            "conversation_id": data.conversation_id, "context_scope": scope}


@router.get("/conversations")
def list_conversations(db: Session = Depends(get_db)):
    rows = db.scalars(select(AssistantConversation).order_by(AssistantConversation.updated_at.desc()).limit(100)).all()
    return [{"id": row.id, "title": row.title or "Neuer Chat", "updated_at": row.updated_at,
             "message_count": len(row.messages or [])} for row in rows]


@router.post("/conversations", status_code=201)
def create_conversation(db: Session = Depends(get_db)):
    row = AssistantConversation(id=str(uuid4()), title="Neuer Chat", messages=[],
                                created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc))
    db.add(row)
    db.commit()
    return {"id": row.id, "title": row.title, "messages": [], "updated_at": row.updated_at}


@router.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: str, db: Session = Depends(get_db)):
    row = db.get(AssistantConversation, conversation_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Chatverlauf nicht gefunden.")
    return {"id": row.id, "title": row.title or "Neuer Chat", "messages": row.messages or [],
            "updated_at": row.updated_at}



@router.get("/conversations/{conversation_id}/export.md", response_class=PlainTextResponse)
def export_conversation_markdown(conversation_id: str, db: Session = Depends(get_db)):
    row = db.get(AssistantConversation, conversation_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Chatverlauf nicht gefunden.")
    lines = [f"# {_markdown_escape(row.title or 'CareerOS Chat')}", "",
             f"Erstellt: {row.created_at.isoformat()}", f"Zuletzt aktualisiert: {row.updated_at.isoformat()}", ""]
    if row.summary:
        lines.extend(["## Lokale Verlaufskondensation", "", _markdown_escape(row.summary), ""])
    lines.append("## Gespräch")
    for message in row.messages or []:
        role = "Du" if message.get("role") == "user" else "CareerOS"
        lines.extend(["", f"### {role}", "", _markdown_escape(str(message.get("content") or ""))])
    return PlainTextResponse("\n".join(lines), media_type="text/markdown; charset=utf-8",
                             headers={"Content-Disposition": f'attachment; filename="careeros-chat-{row.id}.md"'})

@router.delete("/conversations/{conversation_id}", status_code=204)
def delete_conversation(conversation_id: str, db: Session = Depends(get_db)):
    row = db.get(AssistantConversation, conversation_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Chatverlauf nicht gefunden.")
    db.delete(row)
    db.commit()
