"""Versioned, conservative API cost estimates for exactly matched public model rates."""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

# Public Anthropic standard-tier USD rates per million tokens, verified 2026-12-23.
# Cache-write rate is for the 5-minute ephemeral cache marker used by CareerOS.
PRICING_VERSION = "2026-12-23"
ANTHROPIC_RATES = {
    "claude-fable-5-2": {
        "input": Decimal("8.00"), "output": Decimal("40.00"),
        "cache_read": Decimal("0.20"), "cache_write": Decimal("10.00"),
    },
    "claude-opus-5-6": {
        "input": Decimal("4.00"), "output": Decimal("20.00"),
        "cache_read": Decimal("0.20"), "cache_write": Decimal("5.00"),
    },
    "claude-opus-5-5": {
        "input": Decimal("4.00"), "output": Decimal("20.00"),
        "cache_read": Decimal("0.20"), "cache_write": Decimal("5.00"),
    },
    "claude-sonnet-5-6": {
        "input": Decimal("2.00"), "output": Decimal("10.00"),
        "cache_read": Decimal("0.10"), "cache_write": Decimal("2.50"),
    },
    "claude-sonnet-5-5": {
        "input": Decimal("2.00"), "output": Decimal("10.00"),
        "cache_read": Decimal("0.10"), "cache_write": Decimal("2.50"),
    },
    "claude-haiku-5-5": {
        "input": Decimal("0.10"), "output": Decimal("0.50"),
        "cache_read": Decimal("0.01"), "cache_write": Decimal("0.125"),
    },
}


def estimate_provider_cost(provider: str, model: str, usage: dict) -> tuple[float | None, str | None]:
    """Return (USD estimate, pricing version); unknown/incomplete rates stay unknown."""
    if provider != "anthropic":
        return None, None
    model_id = (model or "").casefold()
    rate_key = next((key for key in ANTHROPIC_RATES if model_id == key or model_id.startswith(key + "-")), None)
    rates = ANTHROPIC_RATES.get(rate_key) if rate_key else None
    if rates is None:
        return None, None
    input_tokens = usage.get("input_tokens")
    output_tokens = usage.get("output_tokens")
    if not isinstance(input_tokens, int) or isinstance(input_tokens, bool) or input_tokens < 0:
        return None, None
    if not isinstance(output_tokens, int) or isinstance(output_tokens, bool) or output_tokens < 0:
        return None, None
    cached = usage.get("cached_input_tokens") or 0
    cache_write = usage.get("cache_write_tokens") or 0
    if any(not isinstance(value, int) or isinstance(value, bool) or value < 0 for value in (cached, cache_write)):
        return None, None
    total = (
        Decimal(input_tokens) * rates["input"]
        + Decimal(cached) * rates["cache_read"]
        + Decimal(cache_write) * rates["cache_write"]
        + Decimal(output_tokens) * rates["output"]
    ) / Decimal(1_000_000)
    rounded = total.quantize(Decimal("0.00000001"), rounding=ROUND_HALF_UP)
    return float(rounded), PRICING_VERSION
