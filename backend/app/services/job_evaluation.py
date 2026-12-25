"""Provider-backed job-fit evaluation with local PII redaction and explicit consent."""
from __future__ import annotations

import hashlib
import asyncio
import json
import re
from time import perf_counter
from typing import Any

from app.services import claude_code, codex
from app.services.ai_usage import normalize_usage
from app.services.ai_orchestrator import (
    MAX_PROVIDER_RESPONSE,
    anthropic_cache_minimum,
    bounded_post as _bounded_post,
    estimate_tokens,
    prepare_ai_prompt,
    response_text as _response_text,
)

import httpx

from app.services.ai_providers import PROVIDERS, get_api_key

TIMEOUT = httpx.Timeout(35.0, connect=8.0)
MODEL_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,119}$")


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def payload_digest(payload: dict) -> str:
    return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()


def _extract_model_ids(provider: str, data: dict) -> list[str]:
    if provider == "openai":
        raw = [item.get("id") for item in data.get("data", []) if isinstance(item, dict)]
    elif provider == "anthropic":
        raw = [item.get("id") for item in data.get("data", []) if isinstance(item, dict)]
    else:
        raw = [
            item.get("name", "").removeprefix("models/")
            for item in data.get("models", [])
            if isinstance(item, dict) and "generateContent" in item.get("supportedGenerationMethods", [])
        ]
    return sorted({item for item in raw if isinstance(item, str) and item and MODEL_ID.fullmatch(item)})


async def list_provider_models(provider: str) -> list[str]:
    if provider == "claude_code":
        current = claude_code.status()
        if not current["connected"]:
            raise RuntimeError(current["message"])
        return list(claude_code.MODELS)
    if provider == codex.PROVIDER_ID:
        current = codex.status()
        if not current["connected"]:
            raise RuntimeError(current["message"])
        return await asyncio.to_thread(codex.models)
    if provider not in PROVIDERS:
        raise ValueError("Unbekannter KI-Anbieter.")
    key = get_api_key(provider)
    if not key:
        raise RuntimeError("Für diesen Anbieter ist kein lokaler API-Schlüssel hinterlegt.")
    config = PROVIDERS[provider]
    headers: dict[str, str] = {}
    if provider == "openai":
        headers["Authorization"] = f"Bearer {key}"
    elif provider == "anthropic":
        headers.update({"x-api-key": key, "anthropic-version": "2023-06-01"})
    else:
        headers["x-goog-api-key"] = key
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT, follow_redirects=False, trust_env=False) as client:
            response = await client.get(config["url"], headers=headers)
    except httpx.HTTPError:
        raise RuntimeError("Der KI-Anbieter ist momentan nicht erreichbar.") from None
    if response.status_code != 200:
        raise RuntimeError("Die Modellliste konnte nicht geladen werden. Bitte Verbindung und API-Berechtigungen prüfen.")
    if len(response.content) > MAX_PROVIDER_RESPONSE:
        raise RuntimeError("Die Antwort des Anbieters war unerwartet gross.")
    try:
        data = response.json()
        if not isinstance(data, dict):
            raise ValueError("Invalid model-list shape")
        return _extract_model_ids(provider, data)
    except (ValueError, TypeError, AttributeError):
        raise RuntimeError("Der Anbieter hat eine ungültige Modellliste geliefert.") from None


def _system_prompt() -> str:
    return (
        "Du bist das evidenzorientierte Job-Fit-Gremium von CareerOS. Antworte auf Deutsch (Schweizer Hochdeutsch). "
        "Bewerte die Passung einer Stelle zur beruflichen Faktenbasis, zum Karriereprofil, "
        "zu Ikigai und Likert-Präferenzen. Nutze die Perspektiven und Regeln des Gremiums. "
        "Berücksichtige berufliche Stationen und übertragbare Kompetenzen. "
        "Erfinde keine Erfahrungen, Qualifikationen oder Erfolge. "
        "Unterscheide belegte Fakten, plausible Übertragungen und fehlende Informationen. "
        "Nutze frühere persönliche 1-5-Bewertungen als Präferenzsignale über mehrere Stellen hinweg. "
        "Achte auf wiederkehrende Muster in bevorzugten Aufgaben, Branchen und Fit-Dimensionen; "
        "eine einzelne Bewertung ist kein Beweis und darf keine Profiländerung auslösen. "
        "Bewerte ausschliesslich berufliche Passung; leite keine Schlüsse aus geschützten "
        "oder privaten Merkmalen ab. Gib ausschliesslich ein JSON-Objekt zurück mit: "
        "score (Gesamtpassung als Ganzzahl 1-10), company_fit_score, job_fit_score und ikigai_fit_score "
        "(jeweils Ganzzahl 1-5 und separat begründet mit company_fit_rationale, job_fit_rationale, ikigai_fit_rationale), "
        "search_criterion_scores (Objekt mit den Schlüsseln ikigai, skills, culture, salary, location, work_model, industry, growth; "
        "jeder Wert Ganzzahl 1-5), rationale (kurzer Gesamttext), strengths (Liste von Texten), "
        "gaps (Liste), risks (Liste), evidence (Liste konkreter Belege aus dem Kontext), "
        "unknowns (Liste), recommendation (maximal 3 Sätze), confidence (low|medium|high). "
        "Die drei Teilwerte sind strikt getrennt: Unternehmens-Fit bewertet belegte Werte, Kultur und Arbeitsumfeld; "
        "Stellen-Fit bewertet Aufgaben, Anforderungen und Kompetenzen; Ikigai-Fit bewertet Interessen, Stärken, Werte, "
        "Motivation und gewünschten Beitrag. Nutze für jeden Teilwert eine Skala 1-5: 1 sehr gering, 2 gering, "
        "3 teilweise/unklar, 4 gut, 5 sehr stark. Wenn Unternehmensinformationen fehlen, benenne das und setze "
        "confidence herab. Bewerte zusätzlich jedes der acht Suchkriterien (Ikigai, Skills, Kultur, Gehalt, Standort, "
        "Arbeitsmodell, Branche, Entwicklung) einzeln auf 1-5. Nutze 3 als neutral/unklar, wenn die Anzeige keine "
        "Belege enthält, und markiere fehlende Informationen in unknowns. Diese acht Werte dienen der gewichteten "
        "Sortierung. Der Gesamtwert 1-10 ist separat und darf die Teilwerte nicht ersetzen. "
        "Jeder Eintrag in evidence muss ein wortgetreues kurzes Zitat aus den übermittelten Daten sein; "
        "wenn kein direkter Beleg existiert, gib eine leere Liste zurück. Erfinde keine Zitate. "
        "Wenn wichtige Informationen fehlen, reduziere confidence und benenne sie."
    )


def _provider_request(
    provider: str, model: str, key: str, payload: dict,
    prepared_prompt: tuple[str, str, str, dict] | None = None,
) -> tuple[str, dict, dict]:
    system, user, _full_prompt, _budget = prepared_prompt or prepare_ai_prompt("job_evaluation", _system_prompt(), payload)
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
            {"model": model, "max_tokens": 2800, "temperature": 0.2,
             "system": system_content, "messages": [{"role": "user", "content": user}]},
        )
    return (
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        {"x-goog-api-key": key},
        {"generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"},
         "systemInstruction": {"parts": [{"text": system}]},
         "contents": [{"role": "user", "parts": [{"text": user}]}]},
    )

async def evaluate_with_provider(provider: str, model: str, payload: dict) -> dict:
    if provider != "claude_code" and provider not in PROVIDERS:
        raise ValueError("Unbekannter KI-Anbieter.")
    if not MODEL_ID.fullmatch(model):
        raise ValueError("Ungültige Modellkennung.")
    key = get_api_key(provider)
    if provider != "claude_code" and not key:
        raise RuntimeError("Für diesen Anbieter ist kein lokaler API-Schlüssel hinterlegt.")
    prepared_prompt = prepare_ai_prompt("job_evaluation", _system_prompt(), payload)
    full_prompt = prepared_prompt[2]
    started = perf_counter()
    try:
        if provider == "claude_code":
            response = await claude_code.complete(prepared_prompt[0], prepared_prompt[1], model)
        else:
            url, headers, body = _provider_request(provider, model, key, payload, prepared_prompt=prepared_prompt)
            response = await _bounded_post(url, headers, body)
    except httpx.HTTPError:
        raise RuntimeError("Der KI-Anbieter ist momentan nicht erreichbar. Bitte Internetverbindung prüfen.") from None
    text = _response_text(provider, response)
    if not isinstance(text, str):
        raise RuntimeError("Der KI-Anbieter hat keine gültige Textantwort geliefert.")
    text = text.strip()
    if len(text) > 32_000:
        raise RuntimeError("Die KI-Antwort überschreitet das zulässige Textlimit.")
    try:
        result = json.loads(text)
    except json.JSONDecodeError:
        raise RuntimeError("Die KI-Antwort war kein gültiges JSON. Bitte erneut versuchen.") from None
    if not isinstance(result, dict):
        raise RuntimeError("Die KI-Antwort hat ein ungültiges Format.")
    result["_usage"] = normalize_usage(provider, response, full_prompt, int((perf_counter() - started) * 1000))
    score = result.get("score")
    if isinstance(score, bool) or not isinstance(score, int) or not 1 <= score <= 10:
        raise RuntimeError("Die KI lieferte keinen gültigen Gesamtpassungswert von 1 bis 10.")
    for field in ("company_fit_score", "job_fit_score", "ikigai_fit_score"):
        value = result.get(field)
        if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 5:
            raise RuntimeError("Die KI lieferte keinen gültigen separaten Teilwert von 1 bis 5.")
    for field in ("company_fit_rationale", "job_fit_rationale", "ikigai_fit_rationale"):
        if not isinstance(result.get(field), str) or len(result[field]) > 2000:
            raise RuntimeError("Die KI lieferte keine gültige Begründung für einen Teilwert.")
    criterion_scores = result.get("search_criterion_scores")
    required_criteria = {"ikigai", "skills", "culture", "salary", "location", "work_model", "industry", "growth"}
    if not isinstance(criterion_scores, dict) or set(criterion_scores) != required_criteria:
        raise RuntimeError("Die KI lieferte keine vollständigen Suchkriterien-Bewertungen.")
    if any(isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 5 for value in criterion_scores.values()):
        raise RuntimeError("Ein Suchkriterien-Wert liegt ausserhalb der Skala 1 bis 5.")
    for field in ("strengths", "gaps", "risks", "evidence", "unknowns"):
        if not isinstance(result.get(field), list) or len(result[field]) > 20 or any(not isinstance(x, str) or len(x) > 1200 for x in result[field]):
            raise RuntimeError("Die KI-Antwort enthält ungültige Bewertungsdetails.")
    source_text = canonical_json(payload)
    if any(evidence not in source_text for evidence in result["evidence"]):
        raise RuntimeError("Die KI-Antwort enthält nicht belegbare Zitate. Bitte Bewertung erneut versuchen.")
    for field in ("rationale", "recommendation"):
        if not isinstance(result.get(field), str) or len(result[field]) > 3000:
            raise RuntimeError("Die KI-Antwort enthält ungültige Begründungen.")
    if result.get("confidence") not in {"low", "medium", "high"}:
        raise RuntimeError("Die KI-Antwort enthält keine gültige Konfidenzangabe.")
    return result
