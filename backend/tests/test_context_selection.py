from app.services.master_knowledge import select_knowledge_excerpts


def test_retrieval_keeps_complete_documents_when_within_budget():
    items = [
        {"id": "cv", "title": "Lebenslauf", "source_type": "cv", "tags": [], "content": "Projektleitung und Budgetverantwortung.\n\nFührung eines Teams."},
        {"id": "reference", "title": "Arbeitszeugnis", "source_type": "employment_reference", "tags": [], "content": "Stakeholder-Management und Kundenberatung."},
    ]
    selected, metrics = select_knowledge_excerpts(items, "Projektleitung Teamführung", budget_chars=5000)
    assert [item["id"] for item in selected] == ["cv", "reference"]
    assert selected[0]["content"] == items[0]["content"]
    assert metrics["omitted_chars"] == 0
    assert selected[0]["coverage"]["source_fully_included"] is True


def test_retrieval_ranks_relevant_excerpts_without_cutting_sentences():
    items = [{
        "id": "doc-1", "title": "Arbeitszeugnis", "source_type": "employment_reference", "tags": [],
        "content": (
            "Die Person organisierte interne Veranstaltungen und koordinierte Termine.\n\n"
            "Sie verantwortete Projektleitung, Budgetplanung und Stakeholder-Management.\n\n"
            "Sie pflegte allgemeine Ablagen und unterstützte administrative Aufgaben."
        ),
    }]
    selected, metrics = select_knowledge_excerpts(items, "Projektleitung Budgetplanung", budget_chars=120)
    assert len(selected) == 1
    assert "Projektleitung, Budgetplanung und Stakeholder-Management." in selected[0]["content"]
    assert metrics["omitted_chars"] > 0
    assert selected[0]["coverage"]["source_fully_included"] is False
    assert all(excerpt["text"] in items[0]["content"] for excerpt in selected[0]["selected_excerpts"])


def test_retrieval_does_not_silently_truncate_a_single_long_sentence():
    sentence = "Projektleitung " + ("und Zusammenarbeit " * 180)
    selected, metrics = select_knowledge_excerpts(
        [{"id": "long", "title": "Langer Satz", "source_type": "manual", "tags": [], "content": sentence}],
        "Projektleitung", budget_chars=100,
    )
    assert selected == []
    assert metrics["omitted_chars"] == len(sentence.strip())
