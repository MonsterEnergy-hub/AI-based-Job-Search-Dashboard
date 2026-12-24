"""Local master knowledge context selection shared by CareerOS AI workflows."""
from __future__ import annotations

import re
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.master_knowledge import CommitteeMember, MasterKnowledgeItem, MasterRule
from app.models.profile import CareerProfile
from app.services.privacy import redact_personal_data


DEFAULT_COMMITTEE = [
    ("senior_recruiter", "Senior Recruiter", "Recruiting und ATS", "Prüft Verständlichkeit, Relevanz, Glaubwürdigkeit und ATS-Lesbarkeit.", 10),
    ("hiring_manager", "Hiring Manager", "Fachliche Auswahlentscheidung", "Prüft fachliche Passung, Wirkung im Zielteam und konkrete Belege.", 20),
    ("team_lead", "Teamleitung", "Zusammenarbeit und Umsetzung", "Prüft Zusammenarbeit, Eigenverantwortung, Führung und Umsetzungsstärke.", 30),
    ("organizational_psychology", "Arbeits- und Organisationspsychologie", "Arbeitsverhalten und Motivation", "Betrachtet Motivation, Arbeitsumfeld, Werte und nachhaltige Passung ohne Diagnosen oder geschützte Merkmale.", 40),
    ("media_psychology", "Medienpsychologie", "Wahrnehmung und Informationsverarbeitung", "Prüft kognitive Belastung, Aufmerksamkeit, Verständlichkeit und Vertrauen. Vermeidet manipulative Gestaltung und unnötige Reize.", 45),
    ("career_psychology", "Berufspsychologie", "Berufliche Orientierung und Identität", "Unterstützt die Reflexion von Interessen, Stärken, Werten und realistischen Entwicklungspfaden. Stellt keine Diagnosen und schreibt keine Identität vor.", 47),
    ("social_psychology", "Sozialpsychologie", "Zusammenarbeit und soziale Dynamik", "Berücksichtigt Teamkontext, Rollen, Zusammenarbeit und Zugehörigkeit ohne Stereotype oder geschützte Merkmale zur Auswahl zu verwenden.", 48),
    ("communication", "Kommunikationspsychologie", "Sprache und Wirkung", "Prüft klare, authentische, adressatengerechte Kommunikation ohne Manipulation.", 50),
    ("personality_psychology", "Persönlichkeitspsychologie", "Authentische Wirkung", "Prüft, ob Stärken und Arbeitsstil glaubwürdig und durch Beispiele belegt sind. Keine Diagnosen, Typologien oder Rückschlüsse auf geschützte Merkmale.", 51),
    ("carnegie_principles", "Prinzipien nach Dale Carnegie", "Interesse am Gegenüber", "Simulierte Perspektive nach öffentlich bekannten Grundsätzen: Formuliert aus Sicht des Arbeitgebers, zeigt ehrliches Interesse und konkreten Nutzen. Keine Schmeichelei, keine Zitate, keine Beteiligung der Person.", 52),
    ("lowndes_principles", "Prinzipien nach Leil Lowndes", "Gesprächseinstieg und Verbindung", "Simulierte Perspektive nach öffentlich bekannten Grundsätzen: Achtet auf einen starken ersten Eindruck, passende Wortwahl und natürliche Gesprächsanker. Keine Manipulation, keine Zitate, keine Beteiligung der Person.", 53),
    ("target_team_lead", "Teamlead des Zielthemas", "Fachliche Sicht der ausgeschriebenen Stelle", "Übernimmt die Rolle der Teamleitung aus genau dem Fachgebiet im Stelleninserat: Welche Stationen und Belege überzeugen für diese Aufgabe, was gehört gekürzt oder weiter nach vorne?", 54),
    ("career_strategy", "Karrierestrategie", "Entwicklung und Transfer", "Erkennt übertragbare Kompetenzen, Entwicklungspfade und realistische nächste Schritte.", 60),
    ("quality_control", "Qualitätssicherung", "Fakten und Konsistenz", "Prüft jede Aussage gegen Master-Wissen und Quelldokumente; markiert Lücken statt Fakten zu erfinden.", 70),
]

DEFAULT_RULES = [
    ("master_knowledge", "Master-Wissen verbindlich verwenden", "Nutze bei jeder Bewerbung das freigegebene Master-Wissen und das aktuelle Karriereprofil als gemeinsame Faktenbasis. Berücksichtige relevante Arbeitszeugnisse, Lebenslaufversionen, Projekte und Nutzerfeedback. Erfinde keine Fakten. Weise auf Widersprüche und fehlende Belege hin."),
    ("ikigai", "Ikigai und Motivation berücksichtigen", "Berücksichtige bei Passungsbewertungen die vier Reflexionsperspektiven: Was die Person gerne tut, worin sie gut ist, welchen Beitrag sie leisten möchte und welche Tätigkeiten beruflich tragfähig sein können. Behandle Antworten als veränderbare Präferenzsignale, nicht als Faktenbeweise, Diagnose oder wissenschaftlichen Eignungstest. Leite daraus keine unbelegten Behauptungen ab."),
    ("likert", "Likert-Bewertungen nachvollziehbar nutzen", "Nutze gespeicherte Likert-Skalen und persönliche Bewertungen als Präferenzsignale. Erkläre Kriterien, Gewichtung und Unsicherheit. Eine einzelne Bewertung darf das Master-Profil nicht stillschweigend verändern."),
    ("privacy", "Datenschutz vor jeder KI-Übertragung", "Übermittle niemals private Identifikationsdaten. Verwende ausschliesslich lokal geprüfte, redigierte Inhalte. Berufliche Stationen, Arbeitgeber, Jobtitel und freigegebene berufliche Links dürfen erhalten bleiben."),
    ("truthfulness", "Wahrheitsgetreue Bewerbungen", "Keine erfundenen Fähigkeiten, Erfolge, Abschlüsse, Zeiträume oder Verantwortlichkeiten. Formuliere überzeugend, aber belege jede Aussage im lokalen Master-Wissen."),
]

DEFAULT_KNOWLEDGE_BUDGET_CHARS = 36_000
_WORD_RE = re.compile(r"[\w+#.-]{2,}", re.UNICODE)


def _terms(text: str) -> set[str]:
    return {word.casefold() for word in _WORD_RE.findall(text or "")}


def _chunks(text: str, max_chunk_chars: int = 1_800) -> list[str]:
    """Split only at paragraph/sentence boundaries; never cut a fact mid-string."""
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n|\r?\n", text or "") if part.strip()]
    chunks: list[str] = []
    for paragraph in paragraphs:
        if len(paragraph) <= max_chunk_chars:
            chunks.append(paragraph)
            continue
        sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+", paragraph) if part.strip()]
        current = ""
        for sentence in sentences:
            if current and len(current) + len(sentence) + 1 > max_chunk_chars:
                chunks.append(current)
                current = ""
            current = f"{current} {sentence}".strip()
        if current:
            chunks.append(current)
        # A very long single sentence is retained whole rather than silently truncated.
        if not sentences:
            chunks.append(paragraph)
    return chunks or ([text.strip()] if (text or "").strip() else [])


def select_knowledge_excerpts(
    items: list[dict], query: str, budget_chars: int = DEFAULT_KNOWLEDGE_BUDGET_CHARS
) -> tuple[list[dict], dict]:
    """Select complete, quote-preserving excerpts. Never truncate text to fit a budget."""
    normalized_items = []
    query_terms = _terms(query)
    all_chunks = []
    for item in items:
        content = item.get("content") or ""
        chunks = _chunks(content)
        for index, chunk in enumerate(chunks):
            terms = _terms(chunk)
            overlap = len(query_terms & terms)
            phrase_bonus = 4 if query and query.casefold() in chunk.casefold() else 0
            # Source-type/title/tags are kept as metadata and also influence retrieval.
            metadata_terms = _terms(" ".join([
                str(item.get("title") or ""),
                str(item.get("source_type") or ""),
                " ".join(item.get("tags") or []),
            ]))
            score = overlap * 3 + len(query_terms & metadata_terms) + phrase_bonus
            all_chunks.append({
                "item": item, "index": index, "total": len(chunks),
                "text": chunk, "score": score,
            })
        normalized_items.append((item, chunks))

    total_chars = sum(len(chunk["text"]) for chunk in all_chunks)
    if total_chars <= budget_chars:
        selected = all_chunks
    else:
        # Ensure coverage across sources first, then spend remaining budget on relevance.
        selected = []
        remaining = budget_chars
        by_item: dict[str, list[dict]] = {}
        for chunk in all_chunks:
            by_item.setdefault(str(chunk["item"].get("id") or chunk["item"].get("title")), []).append(chunk)
        source_order = sorted(
            by_item.values(),
            key=lambda group: max((entry["score"] for entry in group), default=0),
            reverse=True,
        )
        for group in source_order:
            best = sorted(group, key=lambda entry: (entry["score"], -entry["index"]), reverse=True)[0]
            if len(best["text"]) <= remaining:
                selected.append(best)
                remaining -= len(best["text"])
        selected_ids = {(str(entry["item"].get("id") or entry["item"].get("title")), entry["index"]) for entry in selected}
        remaining_chunks = sorted(
            (entry for entry in all_chunks
             if (str(entry["item"].get("id") or entry["item"].get("title")), entry["index"]) not in selected_ids),
            key=lambda entry: (entry["score"], -entry["index"]),
            reverse=True,
        )
        for entry in remaining_chunks:
            if len(entry["text"]) <= remaining:
                selected.append(entry)
                remaining -= len(entry["text"])

    selected_by_item: dict[str, list[dict]] = {}
    for entry in selected:
        key = str(entry["item"].get("id") or entry["item"].get("title"))
        selected_by_item.setdefault(key, []).append(entry)

    result = []
    for item, chunks in normalized_items:
        key = str(item.get("id") or item.get("title"))
        chosen = sorted(selected_by_item.get(key, []), key=lambda entry: entry["index"])
        if not chosen:
            continue
        result.append({
            "id": item.get("id"),
            "title": item.get("title"),
            "source_type": item.get("source_type"),
            "tags": item.get("tags") or [],
            "content": "\n\n".join(entry["text"] for entry in chosen),
            "selected_excerpts": [
                {"text": entry["text"], "excerpt_index": entry["index"] + 1, "excerpt_total": entry["total"]}
                for entry in chosen
            ],
            "coverage": {
                "selected_excerpts": len(chosen),
                "available_excerpts": len(chunks),
                "source_fully_included": len(chosen) == len(chunks),
            },
        })
    selected_chars = sum(len(entry["text"]) for entry in selected)
    return result, {
        "method": "keyword_relevance_with_source_coverage",
        "query_term_count": len(query_terms),
        "budget_chars": budget_chars,
        "selected_chars": selected_chars,
        "available_chars": total_chars,
        "omitted_chars": max(0, total_chars - selected_chars),
        "source_count": len(items),
        "selected_source_count": len(result),
        "omitted_source_count": max(0, len(items) - len(result)),
        "note": "Ausgewählte Textstellen bleiben wortgetreu. Es werden keine Textteile mitten im Satz abgeschnitten. Vollständige Quelldokumente bleiben lokal gespeichert.",
    }


def reset_master_knowledge_settings(db: Session) -> None:
    """Restore settings and revoke AI approvals while preserving all personal content."""
    from sqlalchemy import delete

    db.execute(delete(CommitteeMember))
    db.execute(delete(MasterRule))

    # Consent is a setting: after reset every profile/document needs fresh approval.
    for profile in db.scalars(select(CareerProfile)).all():
        profile.ai_reviewed_for_context = False
    for item in db.scalars(select(MasterKnowledgeItem)).all():
        item.reviewed_for_ai = False
        item.active = True

    db.commit()
    ensure_defaults(db)


def ensure_defaults(db: Session) -> None:
    """Add missing baseline settings without overwriting user-customized entries."""
    existing_committee = set(db.scalars(select(CommitteeMember.role_key)).all())
    for key, name, perspective, instructions, order in DEFAULT_COMMITTEE:
        if key not in existing_committee:
            db.add(CommitteeMember(
                role_key=key, name=name, perspective=perspective,
                instructions=instructions, sort_order=order,
            ))

    existing_rules = set(db.scalars(select(MasterRule.rule_key)).all())
    for key, title, instructions in DEFAULT_RULES:
        if key not in existing_rules:
            db.add(MasterRule(
                rule_key=key, title=title, instructions=instructions,
            ))
    db.commit()

def _sanitize(value, personal_values: dict[str, list[str]]):
    if isinstance(value, str):
        return redact_personal_data(value, personal_values=personal_values)["redacted_text"]
    if isinstance(value, list):
        return [_sanitize(item, personal_values) for item in value]
    if isinstance(value, dict):
        return {key: _sanitize(item, personal_values) for key, item in value.items()}
    return value


def _combine_private_values(item_values: dict, profile_values: dict[str, list[str]]) -> dict[str, list[str]]:
    combined = {}
    for key in set(item_values or {}) | set(profile_values):
        combined[key] = list(dict.fromkeys((item_values or {}).get(key, []) + profile_values.get(key, [])))
    return combined


def build_master_context(
    db: Session, *, query: str | None = None,
    knowledge_budget_chars: int = DEFAULT_KNOWLEDGE_BUDGET_CHARS,
) -> dict:
    """Build shared profile context and optionally retrieve relevant approved source excerpts."""
    profile = db.scalar(select(CareerProfile).order_by(CareerProfile.created_at).limit(1))
    profile_context = None
    known_private_values: dict[str, list[str]] = {}
    if profile and profile.ai_reviewed_for_context:
        if profile.full_name:
            known_private_values["name"] = [profile.full_name]
        preferences = dict(profile.preferences or {})
        profile_context = _sanitize({
            "professional_summary": profile.professional_summary,
            "work_history": profile.work_history,
            "education": profile.education,
            "skills": profile.skills,
            "languages": profile.languages,
            "interests": profile.interests,
            "values": profile.values,
            "preferences": preferences,
            "ikigai": profile.ikigai,
            "likert_assessments": profile.likert_assessments,
            "version": profile.version,
        }, known_private_values)

    db_items = db.scalars(
        select(MasterKnowledgeItem)
        .where(MasterKnowledgeItem.active.is_(True), MasterKnowledgeItem.reviewed_for_ai.is_(True))
        .order_by(MasterKnowledgeItem.created_at)
    ).all()
    safe_items = [
        _sanitize({"id": item.id, "title": item.title, "source_type": item.source_type,
                   "content": item.ai_safe_content, "tags": item.tags}, _combine_private_values(item.private_values, known_private_values))
        for item in db_items
    ]
    if query is not None:
        knowledge, selection = select_knowledge_excerpts(safe_items, query, knowledge_budget_chars)
    else:
        knowledge = safe_items
        selection = {
            "method": "full_approved_context",
            "budget_chars": None,
            "selected_chars": sum(len(item.get("content") or "") for item in safe_items),
            "available_chars": sum(len(item.get("content") or "") for item in safe_items),
            "omitted_chars": 0,
            "source_count": len(safe_items),
            "selected_source_count": len(safe_items),
            "omitted_source_count": 0,
        }

    committee = db.scalars(
        select(CommitteeMember).where(CommitteeMember.enabled.is_(True)).order_by(CommitteeMember.sort_order)
    ).all()
    rules = db.scalars(select(MasterRule).where(MasterRule.enabled.is_(True)).order_by(MasterRule.rule_key)).all()
    return {
        "profile": profile_context,
        "ikigai": profile_context.get("ikigai") if profile_context else None,
        "likert_preferences": profile_context.get("likert_assessments") if profile_context else [],
        "profile_requires_review": bool(profile and not profile.ai_reviewed_for_context),
        "knowledge": knowledge,
        "knowledge_selection": selection,
        "committee": [
            _sanitize({"role": member.name, "perspective": member.perspective, "instructions": member.instructions}, known_private_values)
            for member in committee
        ],
        "rules": [
            _sanitize({"key": rule.rule_key, "title": rule.title, "instructions": rule.instructions}, known_private_values)
            for rule in rules
        ],
        "privacy": {"personal_identifiers_included": False, "knowledge_requires_manual_review": True},
    }
