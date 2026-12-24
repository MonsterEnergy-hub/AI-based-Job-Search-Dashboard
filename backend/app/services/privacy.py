"""Local-only detection and redaction of personal identifiers before any AI use.

This module never performs network requests. Callers must pass known personal
values (for example a name or address from a local profile) explicitly.
Automatic detection is a safety net, not a guarantee that all PII is found.
"""
from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass

PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("email", re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")),
    ("phone", re.compile(r"(?<!\w)(?!\d{4}[-/.]\d{1,2}[-/.]\d{1,2}\b)(?:\+\s?\d{1,3}[ .()/-]*)?(?:\(?\d{2,4}\)?[ .()/-]+){2,3}\d{2,4}(?!\w)|(?<!\w)\+?\d{10,15}(?!\w)")),
    ("swiss_ahv", re.compile(r"\b756[ .]?\d{4}[ .]?\d{4}[ .]?\d{2}\b")),
    ("iban", re.compile(r"\b[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]){11,30}\b", re.IGNORECASE)),
    ("street_address", re.compile(r"(?i)\b[\wÀ-ÿ.'’-]+(?:strasse|straße|str\.|weg|gasse|platz|street|road|avenue|lane|drive)\s+\d+[a-z]?\b")),
    ("postal_address", re.compile(r"\b(?!19\d{2}\b|20\d{2}\b)[1-9]\d{3}\s+[A-ZÀ-Ý][a-zà-ÿ'’-]+(?:\s+[A-ZÀ-Ý][a-zà-ÿ'’-]+)?\b")),
)


@dataclass(frozen=True)
class Finding:
    category: str
    placeholder: str
    start: int
    end: int


def redact_personal_data(text: str, personal_values: dict[str, list[str]] | None = None) -> dict:
    """Return locally redacted text and match metadata; never sends content anywhere."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")

    matches: list[tuple[int, int, str, str]] = []
    for category, pattern in PATTERNS:
        matches.extend((m.start(), m.end(), category, m.group(0)) for m in pattern.finditer(text))

    for category, values in (personal_values or {}).items():
        for value in values:
            if not value or not value.strip():
                continue
            for match in re.finditer(re.escape(value.strip()), text, re.IGNORECASE):
                matches.append((match.start(), match.end(), category, match.group(0)))

    # Prefer the longest match at a position and avoid overlapping placeholders.
    matches.sort(key=lambda item: (item[0], -(item[1] - item[0])))
    selected: list[tuple[int, int, str, str]] = []
    cursor = -1
    for item in matches:
        if item[0] >= cursor:
            selected.append(item)
            cursor = item[1]

    counters: defaultdict[str, int] = defaultdict(int)
    placeholders: dict[tuple[str, str], str] = {}
    output: list[str] = []
    findings: list[dict] = []
    cursor = 0
    for start, end, category, value in selected:
        output.append(text[cursor:start])
        key = (category, value.casefold())
        if key not in placeholders:
            counters[category] += 1
            placeholders[key] = f"[{category.upper()}_{counters[category]}]"
        placeholder = placeholders[key]
        output.append(placeholder)
        findings.append({
            "category": category,
            "placeholder": placeholder,
            "start": start,
            "end": end,
        })
        cursor = end
    output.append(text[cursor:])

    return {
        "redacted_text": "".join(output),
        "findings": findings,
        # Automatic detectors cannot reliably identify every name or contextual clue.
        "requires_manual_review": True,
        "contains_detected_personal_data": bool(findings),
    }


def require_reviewed_redacted_text(
    text: str,
    *,
    confirmed_by_user: bool,
    personal_values: dict[str, list[str]] | None = None,
) -> str:
    """Fail closed: no future AI adapter may use text without explicit local review."""
    if not confirmed_by_user:
        raise ValueError("KI-Übertragung blockiert: Die bereinigte Fassung wurde nicht manuell geprüft.")
    # A second scan catches common identifiers accidentally reintroduced during editing.
    result = redact_personal_data(text, personal_values=personal_values)
    if result["findings"]:
        raise ValueError("KI-Übertragung blockiert: Die Fassung enthält weiterhin erkannte persönliche Daten.")
    return text
