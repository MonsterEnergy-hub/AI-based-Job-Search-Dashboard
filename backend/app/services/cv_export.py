"""Local DOCX rendering for reviewed CV drafts; no network access."""
from __future__ import annotations

import io
import re
import zipfile
from collections.abc import Iterable
from xml.sax.saxutils import escape

from app.services.cv_stations import reorder_stations
from app.models.cv_optimization import CVOptimizationDraft
from app.models.master_knowledge import MasterKnowledgeItem


def placeholder_mapping(source: MasterKnowledgeItem, draft: CVOptimizationDraft | None = None) -> dict[str, str]:
    """Read the draft-local mapping, with a safe fallback for drafts created before this migration."""
    if draft and draft.private_placeholder_map:
        return {
            key: value for key, value in draft.private_placeholder_map.items()
            if isinstance(key, str) and isinstance(value, str)
        }
    original = source.original_content or ""
    safe = source.ai_safe_content or ""
    mapping: dict[str, str] = {}
    for finding in source.findings or []:
        if not isinstance(finding, dict):
            continue
        placeholder = finding.get("placeholder")
        start, end = finding.get("start"), finding.get("end")
        if (
            not isinstance(placeholder, str)
            or not re.fullmatch(r"\[[A-Z][A-Z0-9_]{1,80}\]", placeholder)
            or not isinstance(start, int)
            or not isinstance(end, int)
            or start < 0
            or end <= start
            or end > len(original)
            or placeholder not in safe
        ):
            continue
        value = original[start:end]
        if value:
            previous = mapping.get(placeholder)
            if previous is not None and previous != value:
                raise ValueError("Die lokale Platzhalter-Zuordnung ist nicht eindeutig.")
            mapping[placeholder] = value
    return mapping


def export_placeholders(source: MasterKnowledgeItem, draft: CVOptimizationDraft | None = None) -> list[dict[str, str]]:
    """Return only placeholder labels/categories, never the underlying private values."""
    if draft and draft.private_placeholder_map:
        safe_text = draft.export_source_content or source.ai_safe_content or ""
        return [
            {"placeholder": placeholder, "category": placeholder[1:-1].rsplit("_", 1)[0].lower()}
            for placeholder in draft.private_placeholder_map
            if isinstance(placeholder, str) and placeholder in safe_text
        ]
    seen: set[str] = set()
    result: list[dict[str, str]] = []
    for finding in source.findings or []:
        if not isinstance(finding, dict):
            continue
        placeholder = finding.get("placeholder")
        category = finding.get("category")
        if isinstance(placeholder, str) and placeholder not in seen and placeholder in (source.ai_safe_content or ""):
            seen.add(placeholder)
            result.append({"placeholder": placeholder, "category": category if isinstance(category, str) else "private"})
    return result


def _clean_xml_text(value: str) -> str:
    # XML 1.0 excludes most control characters and surrogate code points.
    return "".join(
        char for char in value
        if char in "\t\n\r" or (ord(char) >= 32 and not 0xD800 <= ord(char) <= 0xDFFF)
    )


def compose_cv_text(
    source: MasterKnowledgeItem,
    draft: CVOptimizationDraft,
    accepted_indices: Iterable[int],
    *,
    restore_private_data: bool,
) -> str:
    text = draft.export_source_content or source.ai_safe_content or ""
    suggestions = draft.suggestions or []
    spans: list[tuple[int, int, str]] = []
    accepted = list(accepted_indices)
    # Zuerst die Reihenfolge ändern: Textvorschläge beziehen sich auf den Wortlaut, nicht auf die Position.
    for index in accepted:
        if 0 <= index < len(suggestions) and isinstance(suggestions[index], dict) and suggestions[index].get("kind") == "station_order":
            new_order, old_order = (
                [line.strip() for line in str(suggestions[index].get(field) or "").splitlines() if line.strip()]
                for field in ("proposed_text", "original_text")
            )
            if sorted(new_order) != sorted(old_order):
                raise ValueError("Bei der Reihenfolge dürfen Stationen nur verschoben, nicht umbenannt oder entfernt werden.")
            text = reorder_stations(text, new_order, str(suggestions[index].get("end_before") or ""))
    for index in accepted:
        if index < 0 or index >= len(suggestions):
            raise ValueError("Ein ausgewählter CV-Vorschlag existiert nicht mehr.")
        suggestion = suggestions[index]
        if not isinstance(suggestion, dict):
            raise ValueError("Ein ausgewählter CV-Vorschlag ist ungültig.")
        if suggestion.get("kind") == "station_order":
            continue
        original = suggestion.get("original_text")
        proposed = suggestion.get("proposed_text")
        if not isinstance(original, str) or not original.strip() or not isinstance(proposed, str) or not proposed.strip():
            raise ValueError("Nur Vorschläge mit bisherigem und neuem Text können übernommen werden.")
        if len(proposed) > 5_000:
            raise ValueError("Ein übernommener CV-Vorschlag ist zu lang.")
        if text.count(original) != 1:
            raise ValueError("Der bisherige Text eines ausgewählten Vorschlags kommt nicht genau einmal im Ausgangs-CV vor. Bitte prüfe den Vorschlag.")
        start = text.index(original)
        spans.append((start, start + len(original), _clean_xml_text(proposed)))

    spans.sort(key=lambda item: item[0])
    for previous, current in zip(spans, spans[1:]):
        if current[0] < previous[1]:
            raise ValueError("Ausgewählte CV-Vorschläge überschneiden sich. Bitte übernimm sie einzeln.")
    if spans:
        chunks: list[str] = []
        cursor = 0
        for start, end, proposed in spans:
            chunks.extend((text[cursor:start], proposed))
            cursor = end
        chunks.append(text[cursor:])
        text = "".join(chunks)

    if restore_private_data:
        mapping = placeholder_mapping(source, draft)
        for item in export_placeholders(source, draft):
            placeholder = item["placeholder"]
            if placeholder not in mapping:
                raise ValueError("Mindestens ein Platzhalter kann lokal nicht sicher zugeordnet werden. Export mit persönlichen Daten wurde blockiert.")
            text = text.replace(placeholder, mapping[placeholder])
    return _clean_xml_text(text)


def _run_xml(text: str, *, bold: bool = False, italic: bool = False, size_half_points: int | None = None) -> str:
    properties = []
    if bold:
        properties.append("<w:b/>")
    if italic:
        properties.append("<w:i/>")
    if size_half_points:
        properties.append(f'<w:sz w:val="{size_half_points}"/>')
    run_properties = f"<w:rPr>{''.join(properties)}</w:rPr>" if properties else ""
    return f'<w:r>{run_properties}<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'


def _paragraph_xml(
    text: str,
    *,
    bold: bool = False,
    italic: bool = False,
    size_half_points: int | None = None,
    centered: bool = False,
) -> str:
    alignment = '<w:jc w:val="center"/>' if centered else ""
    paragraph_properties = f"<w:pPr>{alignment}<w:spacing w:after=\"100\"/></w:pPr>"
    return f"<w:p>{paragraph_properties}{_run_xml(text, bold=bold, italic=italic, size_half_points=size_half_points)}</w:p>"


def render_cv_docx(text: str, *, target_role: str, source_title: str) -> bytes:
    """Create a clean, editable OOXML DOCX using only the Python standard library."""
    paragraphs = [
        _paragraph_xml("Lebenslauf", bold=True, size_half_points=40, centered=True),
        _paragraph_xml(_clean_xml_text(target_role), italic=True, size_half_points=22, centered=True),
        _paragraph_xml(""),
    ]
    for line in text.splitlines():
        clean = _clean_xml_text(line).strip()
        if not clean:
            paragraphs.append(_paragraph_xml(""))
        elif clean.startswith(("- ", "• ", "* ")):
            paragraphs.append(_paragraph_xml("• " + clean[2:].strip()))
        elif len(clean) <= 100 and (clean.isupper() or clean.endswith(":")):
            paragraphs.append(_paragraph_xml(clean.rstrip(":"), bold=True, size_half_points=22))
        else:
            paragraphs.append(_paragraph_xml(clean))
    paragraphs.append(_paragraph_xml("CareerOS · Lokal erstellter, bearbeitbarer CV-Entwurf", size_half_points=16, centered=True))

    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f'<w:body>{"".join(paragraphs)}'
        '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="980" w:right="1120" w:bottom="980" w:left="1120" w:header="500" w:footer="500" w:gutter="0"/>'
        '</w:sectPr></w:body></w:document>'
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '</Types>'
    )
    relationships = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        '</Relationships>'
    )
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as package:
        package.writestr("[Content_Types].xml", content_types)
        package.writestr("_rels/.rels", relationships)
        package.writestr("word/document.xml", document_xml)
    return output.getvalue()
