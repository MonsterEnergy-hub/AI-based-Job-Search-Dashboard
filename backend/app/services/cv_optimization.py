"""Evidence-grounded CV optimization using the existing local provider connections."""
from __future__ import annotations

import json
import re
from time import perf_counter
from typing import Any

from app.services import claude_code
from app.services.ai_usage import normalize_usage
from app.services.ai_orchestrator import (
    anthropic_cache_minimum,
    bounded_post as _bounded_post,
    estimate_tokens,
    prepare_ai_prompt,
    response_text as _response_text,
)

from app.services.ai_providers import PROVIDERS, get_api_key
from app.services.cv_stations import reorder_stations

MODEL_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,119}$")


def _system_prompt() -> str:
    return (
        "Du bist CareerOS, ein evidenzorientierter CV-Redaktor. Optimiere den Lebenslauf gezielt "
        "für die angegebene Zielrolle und nutze die freigegebene Master-Wissensbasis, Zeugnisse, "
        "Projekte, Ikigai, Likert-Präferenzen, Gremiumsrollen und Master-Regeln. "
        "WICHTIG: Schreibe in derselben Sprache wie der Ausgangslebenslauf. Übersetze den Lebenslauf "
        "nicht und ändere die Sprache nicht. Erfinde niemals Arbeitgeber, Zeiträume, Abschlüsse, "
        "Kennzahlen, Fähigkeiten, Verantwortlichkeiten oder Erfolge. Jede vorgeschlagene Aussage "
        "muss durch wortgetreue Zitate aus dem übermittelten CV oder freigegebenen Master-Wissen "
        "belegt sein. Nutze nur Belege, die tatsächlich in den Daten stehen. Wenn etwas nicht "
        "belegt ist, formuliere es nicht als Tatsache und nenne es als offene Rückfrage. "
        "Behalte den persönlichen Charakter und die tatsächliche Seniorität bei. "
        "Gib ausschliesslich JSON zurück: summary (kurze Gesamteinschätzung in CV-Sprache), "
        "suggestions (Array mit maximal 25 Objekten; jedes Objekt hat section, original_text, "
        "proposed_text, rationale und evidence als Array wortgetreuer Zitate). "
        "Jeder Vorschlag muss mindestens ein direktes, kurzes, wortgetreues evidence-Zitat haben. "
        "Wenn keine belegbare Verbesserung möglich ist, gib ein leeres suggestions-Array zurück. "
        "Folge dem master_prompt des Nutzers, soweit er diesen Vorgaben nicht widerspricht. "
        "Ausbauen und Kürzen von Stationen gehört in suggestions. Für eine neue Reihenfolge gib zusätzlich "
        "station_order zurück: Objekt mit stations (Array der Kopfzeilen aller Berufsstationen, je exakt die "
        "vollständige erste Zeile der Station aus source_cv, in der neuen Reihenfolge), end_before (exakte Zeile, "
        "die direkt nach der letzten Station folgt, oder leer) und reason. Wenn die Reihenfolge bleiben soll oder "
        "eine Kopfzeile nicht eindeutig ist, gib station_order als null zurück."
    )


def _station_order(value: Any, source_cv: Any) -> dict | None:
    """Nur eine Reihenfolge übernehmen, die sich im CV eindeutig umsetzen lässt; sonst weglassen."""
    text = source_cv.get("content") if isinstance(source_cv, dict) else None
    if not isinstance(value, dict) or not isinstance(text, str) or not isinstance(value.get("stations"), list):
        return None
    stations = [item.strip() for item in value["stations"] if isinstance(item, str)]
    end = value["end_before"] if isinstance(value.get("end_before"), str) else ""
    try:
        reorder_stations(text, stations, end)
    except ValueError:
        return None
    lines = [line.strip() for line in text.splitlines()]
    current = sorted(stations, key=lines.index)
    if current == stations or any(len(line) > 400 for line in stations):
        return None
    reason = value.get("reason")
    return {"section": "Reihenfolge der Stationen", "kind": "station_order", "end_before": end.strip(),
            "original_text": "\n".join(current), "proposed_text": "\n".join(stations),
            "rationale": reason[:2000] if isinstance(reason, str) else "", "evidence": current}


def _request(provider: str, model: str, key: str, system: str, user: str) -> tuple[str, dict, dict]:
    if provider == "openai":
        return (
            "https://api.openai.com/v1/chat/completions",
            {"Authorization": f"Bearer {key}"},
            {"model": model, "temperature": 0.2, "response_format": {"type": "json_object"},
             "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]},
        )
    if provider == "anthropic":
        system_content: str | list[dict] = system
        cache_minimum = anthropic_cache_minimum(model)
        if cache_minimum is not None and estimate_tokens(system) >= cache_minimum:
            system_content = [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}]
        return (
            "https://api.anthropic.com/v1/messages",
            {"x-api-key": key, "anthropic-version": "2023-06-01"},
            {"model": model, "max_tokens": 5000, "temperature": 0.2,
             "system": system_content, "messages": [{"role": "user", "content": user}]},
        )
    return (
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        {"x-goog-api-key": key},
        {"generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"},
         "systemInstruction": {"parts": [{"text": system}]},
         "contents": [{"role": "user", "parts": [{"text": user}]}]},
    )


async def optimize_cv_with_provider(provider: str, model: str, payload: dict) -> dict[str, Any]:
    if (provider != "claude_code" and provider not in PROVIDERS) or not MODEL_ID.fullmatch(model):
        raise ValueError("Ungültiger KI-Anbieter oder Modellname.")
    key = get_api_key(provider)
    if provider != "claude_code" and not key:
        raise RuntimeError("Für diesen Anbieter ist kein lokaler API-Schlüssel hinterlegt.")
    system, user, full_prompt, _budget = prepare_ai_prompt("cv_optimization", _system_prompt(), payload)
    started = perf_counter()
    try:
        if provider == "claude_code":
            response = await claude_code.complete(system, user, model)
        else:
            url, headers, body = _request(provider, model, key, system, user)
            response = await _bounded_post(url, headers, body)
    except Exception as exc:
        from httpx import HTTPError
        if isinstance(exc, HTTPError):
            raise RuntimeError("Der KI-Anbieter ist momentan nicht erreichbar. Bitte Internetverbindung prüfen.") from None
        raise
    raw = _response_text(provider, response)
    if not isinstance(raw, str) or len(raw) > 60_000:
        raise RuntimeError("Die KI-Antwort überschreitet das zulässige Format oder Textlimit.")
    try:
        result = json.loads(raw)
    except json.JSONDecodeError:
        raise RuntimeError("Die KI-Antwort war kein gültiges JSON.") from None
    if not isinstance(result, dict) or not isinstance(result.get("summary"), str) or len(result["summary"]) > 5000:
        raise RuntimeError("Die KI-Antwort enthält keine gültige Zusammenfassung.")
    suggestions = result.get("suggestions")
    if not isinstance(suggestions, list) or len(suggestions) > 25:
        raise RuntimeError("Die KI-Antwort enthält ungültige Änderungsvorschläge.")
    # Evidence must come only from the candidate's CV and approved master knowledge, never from the job ad.
    evidence_source = json.dumps({
        "source_cv": payload.get("source_cv"),
        "career_master_context": payload.get("career_master_context"),
    }, ensure_ascii=False, sort_keys=True)
    validated = []
    for item in suggestions:
        if not isinstance(item, dict):
            raise RuntimeError("Ein CV-Vorschlag hat ein ungültiges Format.")
        fields = ("section", "original_text", "proposed_text", "rationale")
        if any(not isinstance(item.get(field), str) or len(item[field]) > 5000 for field in fields):
            raise RuntimeError("Ein CV-Vorschlag enthält ungültige Textfelder.")
        if item["original_text"] and item["original_text"] not in evidence_source:
            raise RuntimeError("Der bisherige CV-Text ist in den freigegebenen Quellen nicht auffindbar. Der Entwurf wurde verworfen.")
        evidence = item.get("evidence")
        if not isinstance(evidence, list) or not evidence or len(evidence) > 10:
            raise RuntimeError("Jeder CV-Vorschlag benötigt mindestens einen konkreten Beleg.")
        if any(not isinstance(quote, str) or not quote or len(quote) > 1000 or quote not in evidence_source for quote in evidence):
            raise RuntimeError("Ein CV-Vorschlag enthält nicht belegbare Zitate. Der Entwurf wurde verworfen.")
        validated.append({**{field: item[field] for field in fields}, "evidence": evidence})
    order = _station_order(result.get("station_order"), payload.get("source_cv"))
    if order:
        validated = [order, *validated[:24]]
    return {"summary": result["summary"], "suggestions": validated, "_usage": normalize_usage(provider, response, full_prompt, int((perf_counter() - started) * 1000))}
