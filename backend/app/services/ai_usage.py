"""Provider token usage normalization and local telemetry persistence."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.ai_usage import AIUsageEvent
from app.services.ai_pricing import estimate_provider_cost


def normalize_usage(provider: str, response: dict, input_text: str, duration_ms: int) -> dict:
    usage = response.get("usage") if provider != "gemini" else response.get("usageMetadata")
    usage = usage if isinstance(usage, dict) else {}
    if provider == "openai":
        input_tokens = usage.get("prompt_tokens")
        output_tokens = usage.get("completion_tokens")
        details = usage.get("prompt_tokens_details") or {}
        cached = details.get("cached_tokens") if isinstance(details, dict) else None
        cache_write = details.get("cache_write_tokens") if isinstance(details, dict) else None
    elif provider in ("anthropic", "claude_code", "codex"):
        input_tokens = usage.get("input_tokens")
        output_tokens = usage.get("output_tokens")
        cached = usage.get("cache_read_input_tokens")
        cache_write = usage.get("cache_creation_input_tokens")
    else:
        input_tokens = usage.get("promptTokenCount")
        output_tokens = usage.get("candidatesTokenCount")
        cached = usage.get("cachedContentTokenCount")
        cache_write = usage.get("cacheWriteTokenCount")
    valid = lambda value: value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else None
    input_tokens, output_tokens, cached, cache_write = valid(input_tokens), valid(output_tokens), valid(cached), valid(cache_write)
    return {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cached_input_tokens": cached,
        "cache_write_tokens": cache_write,
        "estimated_input_tokens": None if input_tokens is not None else max(1, (len(input_text) + 3) // 4),
        "duration_ms": max(0, duration_ms),
        "usage_source": "provider" if input_tokens is not None or output_tokens is not None else "estimated",
    }


def record_usage(db: Session, task: str, provider: str, model: str, usage: dict | None) -> None:
    if not isinstance(usage, dict):
        return
    cost, pricing_version = estimate_provider_cost(provider, model, usage)
    db.add(AIUsageEvent(
        task=task, provider=provider, model=model, **usage,
        cost_estimate_usd=cost, pricing_version=pricing_version,
    ))
