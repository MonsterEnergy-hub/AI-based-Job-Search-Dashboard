"""Ganze Berufsstationen im Lebenslauf umordnen, ohne Text zu verändern oder zu verlieren."""
from __future__ import annotations

import re

MAX_STATIONS = 10
_NEXT_SECTION = re.compile(
    r"(?:aus-? ?(?:und|&) weiterbildung(?:en)?|ausbildung(?:en)?|weiterbildung(?:en)?|bildung|studium|sprachen|sprachkenntnisse|"
    r"kenntnisse|fähigkeiten|kompetenzen|it-kenntnisse|zertifikate|projekte|publikationen|referenzen|interessen|hobbys|ehrenamt|"
    r"freiwilligenarbeit|education|skills|languages|certifications?|projects|publications|references|interests|volunteering)\s*:?",
    re.IGNORECASE,
)


def reorder_stations(text: str, stations: list[str], end_before: str = "") -> str:
    """Blöcke von Kopfzeile bis Kopfzeile neu anordnen. Mehrdeutiges wird abgelehnt statt geraten."""
    if not 2 <= len(stations) <= MAX_STATIONS or len(set(stations)) != len(stations) or not all(stations):
        raise ValueError("Die Reihenfolge der Stationen ist ungültig.")
    lines = text.splitlines()
    stripped = [line.strip() for line in lines]
    if any(stripped.count(station) != 1 for station in stations):
        raise ValueError("Eine Station kommt im Ausgangs-CV nicht genau einmal vor. Die Reihenfolge kann nicht sicher geändert werden.")
    starts = sorted(stripped.index(station) for station in stations)
    if any(_NEXT_SECTION.fullmatch(stripped[index]) for index in range(starts[0], starts[-1])):
        raise ValueError("Zwischen den Stationen liegt ein anderer Abschnitt. Die Reihenfolge kann nicht sicher geändert werden.")
    end = len(lines)
    marker = end_before.strip()
    if marker:
        end = next((index for index in range(starts[-1] + 1, len(lines)) if stripped[index] == marker), -1)
        if end < 0:
            raise ValueError("Das Ende der Berufsstationen ist nicht eindeutig.")
    # Steht vorher ein neuer Abschnitt wie «Ausbildung», endet die letzte Station dort.
    end = next((index for index in range(starts[-1] + 1, end) if _NEXT_SECTION.fullmatch(stripped[index])), end)
    blocks = {}
    for start, stop in zip(starts, [*starts[1:], end]):
        block = lines[start:stop]
        while block and not block[-1].strip():
            block.pop()
        blocks[stripped[start]] = block
    spaced = any(not stripped[start - 1] for start in starts[1:])
    ordered: list[str] = []
    for position, station in enumerate(stations):
        if position and spaced:
            ordered.append("")
        ordered.extend(blocks[station])
    if end < len(lines) and not stripped[end - 1]:
        ordered.append("")
    return "\n".join([*lines[:starts[0]], *ordered, *lines[end:]])
