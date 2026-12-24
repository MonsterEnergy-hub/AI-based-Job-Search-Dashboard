"""Synthetic, non-PII retrieval benchmark: critical job evidence must survive context selection."""
from app.services.master_knowledge import select_knowledge_excerpts


def test_retrieval_benchmark_preserves_all_gold_evidence_for_target_role():
    items = [
        {
            "id": "cv", "title": "CV", "source_type": "cv", "tags": ["Projektleitung"],
            "content": (
                "Organisierte interne Team-Events und pflegte Kalender.\n\n"
                "Leitete bereichsübergreifende Projekte und verantwortete Budgetplanung bis CHF 250000."
            ),
        },
        {
            "id": "reference", "title": "Arbeitszeugnis", "source_type": "employment_reference", "tags": ["Führung"],
            "content": (
                "Unterstützte die monatliche Ablage und administrative Prozesse.\n\n"
                "Koordinierte Stakeholder aus fünf Fachbereichen und führte ein Team von sechs Mitarbeitenden."
            ),
        },
        {
            "id": "project", "title": "Projektportfolio", "source_type": "project", "tags": ["Transformation"],
            "content": (
                "Nahm an allgemeinen Weiterbildungen teil.\n\n"
                "Steuerte eine digitale Transformation mit klaren Meilensteinen und messbarem Risikomanagement."
            ),
        },
    ]
    gold_evidence = [
        "Leitete bereichsübergreifende Projekte und verantwortete Budgetplanung bis CHF 250000.",
        "Koordinierte Stakeholder aus fünf Fachbereichen und führte ein Team von sechs Mitarbeitenden.",
        "Steuerte eine digitale Transformation mit klaren Meilensteinen und messbarem Risikomanagement.",
    ]
    selected, metrics = select_knowledge_excerpts(
        items,
        "Senior Project Manager Projektleitung Budgetplanung Stakeholder Teamführung Transformation",
        budget_chars=400,
    )
    selected_text = "\n".join(item["content"] for item in selected)
    evidence_recall = sum(1 for quote in gold_evidence if quote in selected_text) / len(gold_evidence)
    assert evidence_recall == 1.0
    assert metrics["selected_source_count"] == 3
    assert metrics["selected_chars"] <= metrics["budget_chars"]


def test_full_source_cv_and_profile_signals_are_not_removed_from_provider_prompt():
    from app.services.ai_orchestrator import prepare_ai_prompt

    source_cv = "Vollständiger CV-Abschnitt mit Berufsstationen, Zeiträumen und allen Erfolgsbelegen."
    payload = {
        "source_cv": source_cv,
        "career_master_context": {
            "profile": {"work_history": [{"role": "Project Manager"}]},
            "ikigai": {"values": ["Autonomie"]},
            "likert_preferences": [{"criterion": "Teamführung", "score": 5}],
            "committee": [{"role": "Senior Recruiter"}],
            "rules": [{"key": "truthfulness"}],
            "knowledge": [{"title": "Arbeitszeugnis", "content": "Projektleitung und Budgetplanung."}],
        },
    }
    system, user, _, _ = prepare_ai_prompt("cv_optimization", "CV optimization rules.", payload)
    assert source_cv in user
    assert "Project Manager" in system
    assert "Autonomie" in system
    assert "Teamführung" in system
    assert "Senior Recruiter" in system
    assert "Projektleitung und Budgetplanung." in user
