"""Local-only aggregate AI usage and efficiency dashboard."""
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.ai_usage import AIUsageEvent

router = APIRouter(prefix="/ai-usage", tags=["KI-Verbrauch"])


@router.get("/summary")
def usage_summary(days: int = Query(default=30, ge=1, le=365), db: Session = Depends(get_db)):
    """Return aggregate counters only; never return prompts, payloads, keys, or document text."""
    since = datetime.now(timezone.utc) - timedelta(days=days)
    rows = db.execute(
        select(
            AIUsageEvent.task,
            AIUsageEvent.provider,
            AIUsageEvent.model,
            func.count(AIUsageEvent.id),
            func.sum(AIUsageEvent.input_tokens),
            func.sum(AIUsageEvent.output_tokens),
            func.sum(AIUsageEvent.cached_input_tokens),
            func.sum(AIUsageEvent.cache_write_tokens),
            func.sum(AIUsageEvent.estimated_input_tokens),
            func.avg(AIUsageEvent.duration_ms),
            func.sum(AIUsageEvent.duration_ms),
            func.sum(AIUsageEvent.cost_estimate_usd),
            func.count(AIUsageEvent.cost_estimate_usd),
        )
        .where(AIUsageEvent.created_at >= since)
        .group_by(AIUsageEvent.task, AIUsageEvent.provider, AIUsageEvent.model)
        .order_by(AIUsageEvent.provider, AIUsageEvent.model, AIUsageEvent.task)
    ).all()
    groups = [{
        "task": row[0], "provider": row[1], "model": row[2], "requests": row[3],
        "input_tokens": row[4] or 0, "output_tokens": row[5] or 0,
        "cached_input_tokens": row[6] or 0, "cache_write_tokens": row[7] or 0, "estimated_input_tokens": row[8] or 0,
        "average_duration_ms": round(row[9] or 0), "total_duration_ms": row[10] or 0,
        "cost_estimate_usd": row[11], "priced_requests": row[12] or 0,
    } for row in rows]
    return {
        "period_days": days,
        "requests": sum(item["requests"] for item in groups),
        "reported_input_tokens": sum(item["input_tokens"] for item in groups),
        "reported_output_tokens": sum(item["output_tokens"] for item in groups),
        "cached_input_tokens": sum(item["cached_input_tokens"] for item in groups),
        "cache_write_tokens": sum(item["cache_write_tokens"] for item in groups),
        "estimated_input_tokens": sum(item["estimated_input_tokens"] for item in groups),
        "groups": groups,
        "average_duration_ms": round(sum(item["total_duration_ms"] for item in groups) / max(1, sum(item["requests"] for item in groups))),
        "cost_estimate_usd": (
            sum(item["cost_estimate_usd"] or 0 for item in groups)
            if sum(item["priced_requests"] for item in groups) else None
        ),
        "priced_requests": sum(item["priced_requests"] for item in groups),
        "unpriced_requests": max(0, sum(item["requests"] for item in groups) - sum(item["priced_requests"] for item in groups)),
        "cost_note": "USD-Schätzung nur für exakt erkannte Anthropic-Modelle mit verifizierten Standardpreisen (Preisstand 23.12.2026). Nicht abgedeckte Modelle/Provider sind ausgeschlossen; Steuern, Rabatte und individuelle Tarife können abweichen.",
    }
