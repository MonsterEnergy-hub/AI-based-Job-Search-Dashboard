import json

from app.models.profile import CareerProfile

PLATFORM_GUIDANCE = {
    "general": ("Allgemeine Websuche", "Nutze präzise Suchoperatoren, Original-Karriereseiten und aktuelle Veröffentlichungsdaten. Trenne echte Stellenanzeigen von allgemeinen Unternehmenshinweisen."),
    "linkedin": ("LinkedIn Jobs", "Nutze LinkedIn-Jobfilter für Ort, Beschäftigungsart, Erfahrungsniveau und Veröffentlichungsdatum. Ergänze alternative Jobtitel und Synonyme. Verifiziere jede Anzeige auf der Original-Karriereseite."),
    "indeed": ("Indeed", "Nutze Indeed-Suchbegriffe und Filter für Ort, Pensum, Arbeitsmodell und Veröffentlichungsdatum. Prüfe die Anzeige beim ausschreibenden Unternehmen."),
    "jobs_ch": ("jobs.ch", "Nutze Schweizer Schreibweisen und Begriffe. Berücksichtige Region/Kanton, Pensum in Prozent, Festanstellung und Hybrid-/Remote-Angaben. Prüfe Originalquelle und Aktualität."),
    "jobscout24": ("JobScout24", "Nutze Schweizer Jobtitel, regionale Filter, Pensum und Vertragsart. Prüfe die Original-Karriereseite und vermeide doppelte Vermittleranzeigen."),
    "company_sites": ("Unternehmens-Karriereseiten", "Suche direkt auf Unternehmensseiten und ATS-Portalen. Wenn keine offene Stelle existiert, kennzeichne mögliche passende Abteilungen separat als spekulative Initiativbewerbung; erfinde keine Vakanz."),
}


def _list(values: list, key: str | None = None) -> list[str]:
    result = []
    for value in values or []:
        if isinstance(value, str):
            text = value.strip()
        elif isinstance(value, dict):
            text = str(value.get(key or "name") or value.get("title") or "").strip()
        else:
            text = ""
        if text and text not in result:
            result.append(text)
    return result


def _compact_ikigai(data: dict | None) -> dict:
    """Use the synthesis and a bounded answer sample, not the full raw interview on every prompt."""
    source = data if isinstance(data, dict) else {}
    synthesis = source.get("synthesis")
    result = synthesis.get("result") if isinstance(synthesis, dict) else None
    if isinstance(result, dict):
        compact = {
            key: result.get(key) for key in (
                "executive_summary", "four_perspectives", "recurring_patterns",
                "career_directions", "work_environment", "non_negotiables",
                "next_steps", "confidence",
            ) if result.get(key) is not None
        }
        return compact
    interview = source.get("interview")
    answers = interview.get("answers") if isinstance(interview, dict) else None
    if isinstance(answers, dict):
        bounded = {}
        budget = 8_000
        for key, value in answers.items():
            if budget <= 0:
                break
            if isinstance(value, str) and value.strip():
                item = value.strip()[:350]
                bounded[str(key)[:30]] = item
                budget -= len(item)
        return {"interview_answer_sample": bounded, "note": "Gekürzte Antworten; keine Volltranskription."}

    # Older profiles store the four Ikigai perspectives directly at the top level.
    legacy_keys = ("enjoy", "strengths", "world_needs", "paid_for")
    legacy = {
        key: source[key] for key in legacy_keys
        if key in source and source[key] not in (None, "", [], {})
    }
    return legacy


def build_search_prompt(profile: CareerProfile, platform: str, additional: str | None = None, previous_ratings: list[dict] | None = None, master_context: dict | None = None) -> str:
    label, guidance = PLATFORM_GUIDANCE[platform]
    preferences = profile.preferences or {}
    roles = _list(preferences.get("target_roles", []))
    industries = _list(preferences.get("preferred_industries", []))
    excluded = _list(preferences.get("excluded_industries", []))
    exclusions = _list(preferences.get("exclude_terms", []))
    skills = _list(profile.skills)
    interests = _list(profile.interests)
    values = _list(profile.values)
    locations = _list(preferences.get("locations", []))
    if preferences.get("location"):
        locations.insert(0, str(preferences["location"]))
    locations = list(dict.fromkeys(locations))
    search_weights = preferences.get("search_weights", {})
    work_model = preferences.get("work_model", "Offen")
    employment = preferences.get("employment_percent", "Flexibel")
    salary = preferences.get("salary_expectation", "Nicht festgelegt")
    language = preferences.get("search_language", "Deutsch und Englisch")
    ikigai = json.dumps(_compact_ikigai(profile.ikigai), ensure_ascii=False)
    likert = json.dumps(profile.likert_assessments or [], ensure_ascii=False)
    feedback = json.dumps(previous_ratings or [], ensure_ascii=False) if previous_ratings else "Noch keine bewerteten Stellen vorhanden."
    context = master_context or {}
    knowledge_sources = []
    total_chars = 0
    for source in context.get("knowledge", []):
        if total_chars >= 40_000 or len(knowledge_sources) >= 10:
            break
        content = str(source.get("content") or "")[:8_000]
        remaining = 40_000 - total_chars
        content = content[:remaining]
        if content.strip():
            knowledge_sources.append({
                "title": source.get("title", "Wissensquelle"),
                "type": source.get("source_type", "manual"),
                "tags": source.get("tags", []),
                "verified_evidence": content,
            })
            total_chars += len(content)
    master_knowledge_text = json.dumps(knowledge_sources, ensure_ascii=False) if knowledge_sources else "Keine zusätzlich freigegebenen Dokumente."
    committee_text = json.dumps(context.get("committee", []), ensure_ascii=False)
    rules_text = json.dumps(context.get("rules", []), ensure_ascii=False)


    lines = [
        f"# Suchauftrag: {label}",
        "",
        "Du unterstützt eine strukturierte, faktenbasierte Stellensuche. Verwende das folgende Profil als Suchgrundlage.",
        "Erfinde niemals Stellen, Unternehmen, Anforderungen, Gehälter oder Quellen. Gib pro Treffer eine Original-URL und ein Prüfdatum an.",
        "",
        "## Kandidatenprofil",
        f"- Beruflicher Überblick: {profile.professional_summary or 'Noch nicht angegeben'}",
        f"- Zielrollen und alternative Jobtitel: {', '.join(roles) or 'Aus dem bisherigen Werdegang ableiten und als Vorschlag markieren'}",
        f"- Kompetenzen: {', '.join(skills) or 'Noch nicht angegeben'}",
        f"- Interessen und bevorzugte Aufgaben: {', '.join(interests) or 'Noch nicht angegeben'}",
        f"- Berufliche Werte: {', '.join(values) or 'Noch nicht angegeben'}",
        f"- Ikigai-Synthese (kompakter, priorisierter Kontext): {ikigai}",
        f"- Aktuelle Suchgewichtung (1–5): {json.dumps(search_weights, ensure_ascii=False)}",
        f"- Persönliche Likert-Bewertungen und Präferenzen: {likert}",
        f"- Bevorzugte Branchen: {', '.join(industries) or 'Offen'}",
        f"- Auszuschliessende Branchen: {', '.join(excluded) or 'Keine angegeben'}",
        "",
        "## Freigegebene Master-Wissensquellen (lokal geprüft und datenschutzbereinigt)",
        "Nutze diese beruflichen Belege als verbindliche Faktenbasis. Arbeitszeugnisse, frühere CVs, Zertifikate, Projekte und manuelle Notizen können relevante Belege enthalten. Zitiere oder paraphrasiere nur, was tatsächlich im Inhalt steht; löse Widersprüche nicht durch Raten.",
        master_knowledge_text,
        "",
        "## KI-Gremium: aktive fachliche Perspektiven",
        "Wende die folgenden Perspektiven bei der Bewertung und Priorisierung an. Sie sind simulierte Rollen, keine realen Personen:",
        committee_text,
        "",
        "## Verborgene Master-Regeln",
        "Diese vom Nutzer gepflegten Regeln gelten zusätzlich zu den allgemeinen Wahrheits- und Datenschutzregeln:",
        rules_text,
        "",
        "## Rahmenbedingungen",
        f"- Regionen: {', '.join(locations) or 'Noch festzulegen'}",
        f"- Arbeitsmodell: {work_model}",
        f"- Pensum: {employment}",
        f"- Gehaltsvorstellung: {salary}",
        f"- Suchsprachen: {language}",
        f"- Auszuschliessende Begriffe: {', '.join(exclusions) or 'Keine angegeben'}",
        "",
        "## Suchstrategie",
        guidance,
        "- Suche auch nach verwandten Jobtiteln, übertragbaren Kompetenzen und angrenzenden Branchen.",
        "- Unterscheide klar zwischen verifizierter offener Stelle, unvollständig verifizierter Stelle und spekulativem Unternehmenspotenzial.",
        "- Berücksichtige nur sachlich relevante berufliche Kriterien. Verwende keine geschützten persönlichen Merkmale als Filter.",
        "- Nenne bei jedem Treffer Titel, Unternehmen, Ort, Pensum, Arbeitsmodell, Veröffentlichungsdatum (falls verfügbar), Quelle, Original-URL und Verifikationsstatus.",
        "- Markiere fehlende Angaben ausdrücklich als unbekannt und begründe, warum ein Treffer passen könnte.",
        "- Entferne Duplikate und führe mehrere Fundstellen derselben Stelle zusammen.",
        "",
        "## Bewertungs- und Lernlogik",
        "- Bewerte jede Stelle mit einer KI-Passung von 1 bis 10 anhand Aufgaben, Anforderungen, belegten Kompetenzen, Ikigai und persönlichen Likert-Präferenzen.",
        "- Nutze frühere persönliche Bewertungen als Feedback zu Aufgaben, Branchen und Arbeitsbedingungen, nicht als starre Wahrheit.",
        f"- Frühere Bewertungen (KI 1–10 / persönlich 1–5): {feedback}",
        "- Gib KI-Passung und persönliche Bewertung getrennt aus. Erfinde keine persönliche Bewertung; ohne Nutzerurteil bleibt sie offen.",
        "",
        "## Gewünschtes Ergebnis",
        "Erstelle eine priorisierte Liste der passendsten Möglichkeiten mit einer kurzen, belegbaren Begründung und offenen Fragen zur Prüfung.",
    ]
    if additional and additional.strip():
        lines.extend(["", "## Zusätzliche Anweisungen", additional.strip()])
    return "\n".join(lines)


def generate_all(profile: CareerProfile, platforms: list[str], additional: str | None = None, previous_ratings: list[dict] | None = None, master_context: dict | None = None) -> list[dict]:
    unique = list(dict.fromkeys(platforms))
    invalid = [platform for platform in unique if platform not in PLATFORM_GUIDANCE]
    if invalid:
        raise ValueError(f"Unbekannte Suchplattform(en): {', '.join(invalid)}")
    return [{"platform": platform, "prompt_text": build_search_prompt(profile, platform, additional, previous_ratings, master_context)} for platform in unique]
