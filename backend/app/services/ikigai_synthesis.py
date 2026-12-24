"""Evidence-based synthesis of the locally stored Ikigai interview."""
from __future__ import annotations

import json
import re
from time import perf_counter

from app.services import claude_code
from app.services.ai_orchestrator import bounded_post, prepare_ai_prompt, response_text
from app.services.ai_providers import PROVIDERS, get_api_key
from app.services.ai_usage import normalize_usage

MODEL_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,119}$")


def synthesize_ikigai_prompt() -> str:
    return (
        "Du bist CareerOS, ein evidenzorientiertes Team aus Berufsberatung, Arbeits- und "
        "Organisationspsychologie, Recruiting und Karrierestrategie. Analysiere das Interview "
        "als Reflexionsmaterial, nicht als Diagnose, Persönlichkeitstest oder objektive Eignungsmessung. "
        "Trenne ausdrücklich: direkte Selbstaussagen, wiederkehrende Muster, Hypothesen und offene Fragen. "
        "Erfinde keine Qualifikationen, Erfolge, Marktchancen oder persönlichen Eigenschaften. "
        "Berücksichtige alle sechs Lebens- und Arbeitsbereiche und die vier Ikigai-Perspektiven. "
        "Zeige Spannungen und Zielkonflikte respektvoll, etwa Sicherheit versus Freiheit oder Einkommen "
        "versus Sinn. Schlage 3 bis 5 konkrete berufliche Richtungen vor; jede mit Begründung, passenden "
        "Tätigkeitsbeispielen, möglichen Branchen/Rollen, Risiken/Unsicherheiten und einem kleinen "
        "validierenden Experiment für die nächsten 30 Tage. Unterscheide Ikigai-Fit von realistischer "
        "Markt-/Qualifikationspassung; gib keine Scheingenauigkeit in Form eines Scores aus. "
        "Schreibe auf Deutsch (Schweizer Hochdeutsch), klar und differenziert. Gib ausschliesslich JSON "
        "mit diesen Schlüsseln zurück: executive_summary (string), recurring_patterns (array of objects "
        "mit pattern, evidence, interpretation), four_perspectives (object mit love, good_at, world_needs, "
        "paid_for; je string), tensions_and_questions (array of objects mit tension, why_it_matters, "
        "question), career_directions (array of objects mit title, rationale, role_examples, industries, "
        "fit_signals, gaps_and_uncertainties, 30_day_experiment), work_environment (array of strings), "
        "non_negotiables (array of strings), next_steps (array of strings), confidence (low|medium|high). "
        "Jede evidence muss auf konkrete Interviewantworten verweisen, keine Zitate erfinden. "
        "Wenn Antworten fehlen oder widersprüchlich sind, benenne dies transparent."
    )


async def synthesize_with_provider(provider: str, model: str, payload: dict) -> dict:
    if (provider != "claude_code" and provider not in PROVIDERS) or not MODEL_ID.fullmatch(model):
        raise ValueError("Ungültiger KI-Anbieter oder Modellname.")
    key = get_api_key(provider)
    if provider != "claude_code" and not key:
        raise RuntimeError("Für diesen Anbieter ist kein lokaler API-Schlüssel hinterlegt.")
    system, user, full_prompt, _ = prepare_ai_prompt("job_evaluation", synthesize_ikigai_prompt(), payload)
    if provider == "claude_code":
        url, headers, body = "", {}, {}
    elif provider == "openai":
        url = "https://api.openai.com/v1/chat/completions"
        headers = {"Authorization": f"Bearer {key}"}
        body = {"model": model, "temperature": 0.2, "response_format": {"type": "json_object"},
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    elif provider == "anthropic":
        url = "https://api.anthropic.com/v1/messages"
        headers = {"x-api-key": key, "anthropic-version": "2023-06-01"}
        body = {"model": model, "max_tokens": 7000, "temperature": 0.2,
                "system": system, "messages": [{"role": "user", "content": user}]}
    else:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        headers = {"x-goog-api-key": key}
        body = {"generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"},
                "systemInstruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": user}]}]}
    started = perf_counter()
    try:
        response = await (claude_code.complete(system, user, model) if provider == "claude_code" else bounded_post(url, headers, body))
    except Exception as exc:
        import httpx
        if isinstance(exc, httpx.HTTPError):
            raise RuntimeError("Der KI-Anbieter ist momentan nicht erreichbar.") from None
        raise
    raw = response_text(provider, response)
    if not isinstance(raw, str) or len(raw) > 50_000:
        raise RuntimeError("Die KI-Antwort überschreitet das zulässige Textlimit.")
    try:
        result = json.loads(raw)
    except json.JSONDecodeError:
        raise RuntimeError("Die KI-Antwort war kein gültiges JSON.") from None
    required = ("executive_summary", "recurring_patterns", "four_perspectives", "tensions_and_questions",
                "career_directions", "work_environment", "non_negotiables", "next_steps", "confidence")
    if not isinstance(result, dict) or any(key not in result for key in required):
        raise RuntimeError("Die KI-Antwort ist unvollständig und wurde nicht gespeichert.")
    if not isinstance(result["executive_summary"], str) or len(result["executive_summary"]) > 8000:
        raise RuntimeError("Die KI-Antwort enthält keine gültige Zusammenfassung.")
    if not isinstance(result["career_directions"], list) or len(result["career_directions"]) > 8:
        raise RuntimeError("Die KI-Antwort enthält ungültige Karriereoptionen.")
    for key in ("recurring_patterns", "tensions_and_questions", "work_environment", "non_negotiables", "next_steps"):
        if not isinstance(result[key], list) or len(result[key]) > 30:
            raise RuntimeError("Die KI-Antwort enthält ungültige Listen.")
    if not isinstance(result["four_perspectives"], dict):
        raise RuntimeError("Die vier Ikigai-Perspektiven fehlen.")
    result["_usage"] = normalize_usage(provider, response, full_prompt, int((perf_counter() - started) * 1000))
    return result
