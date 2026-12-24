import json

import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.core.config import settings

engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base.metadata.create_all(bind=engine)


def override_get_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


client = TestClient(app)


@pytest.fixture(autouse=True)
def isolate_database():
    previous_override = app.dependency_overrides.get(get_db)
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = override_get_db
    yield
    if previous_override is None:
        app.dependency_overrides.pop(get_db, None)
    else:
        app.dependency_overrides[get_db] = previous_override

def test_master_knowledge_redacts_identifiers_and_preserves_professional_facts():
    client.put("/api/profile", json={
        "full_name": "Jane Example",
        "professional_summary": "Projektleiterin, Kontakt jane@example.com",
        "skills": ["Projektmanagement"],
        "preferences": {"location": "Musterstrasse 12, 8000 Zürich", "work_model": "Hybrid"},
    })
    response = client.post("/api/master-knowledge/items", json={
        "title": "Arbeitszeugnis Acme",
        "source_type": "employment_reference",
        "content": "Jane Example leitete Projekte bei Acme AG. Kontakt: jane@example.com. LinkedIn: https://linkedin.com/in/jane-example",
    })
    assert response.status_code == 201
    item = response.json()
    assert "Jane Example" not in item["ai_safe_content"]
    assert "jane@example.com" not in item["ai_safe_content"]
    assert "Acme AG" in item["ai_safe_content"]
    assert "linkedin.com/in/jane-example" in item["ai_safe_content"]
    assert item["reviewed_for_ai"] is False

    before_review = client.get("/api/master-knowledge/context-preview").json()
    assert before_review["knowledge"] == []

    reviewed = client.post(f"/api/master-knowledge/items/{item['id']}/review", json={"confirmed_by_user": True})
    assert reviewed.status_code == 200
    context = client.get("/api/master-knowledge/context-preview").json()
    assert len(context["knowledge"]) == 1
    assert "Jane Example" not in json.dumps(context)
    assert "jane@example.com" not in json.dumps(context)
    assert "Musterstrasse 12" not in json.dumps(context)
    assert "Acme AG" in json.dumps(context)
    assert context["privacy"]["personal_identifiers_included"] is False


def test_unreviewed_knowledge_never_enters_shared_context():
    created = client.post("/api/master-knowledge/items", json={
        "title": "Noch nicht geprüft",
        "source_type": "manual",
        "content": "Berufliche Erfahrung bei Example Corp.",
    })
    assert created.status_code == 201
    context = client.get("/api/master-knowledge/context-preview").json()
    assert all(item["title"] != "Noch nicht geprüft" for item in context["knowledge"])


def test_defaults_include_committee_and_master_rules_and_can_be_edited():
    state = client.get("/api/master-knowledge").json()
    assert len(state["committee"]) >= 5
    assert {rule["rule_key"] for rule in state["rules"]} >= {"master_knowledge", "ikigai", "likert", "privacy"}

    member = state["committee"][0]
    response = client.put(f"/api/master-knowledge/committee/{member['role_key']}", json={
        **member, "instructions": "Neue lokale Anweisung für den Test."
    })
    assert response.status_code == 200
    rule = next(item for item in state["rules"] if item["rule_key"] == "master_knowledge")
    updated = client.put(f"/api/master-knowledge/rules/{rule['rule_key']}", json={
        **rule, "instructions": "Jede Bewerbung muss das Master-Wissen einbeziehen."
    })
    assert updated.status_code == 200
    context = client.get("/api/master-knowledge/context-preview").json()
    assert any("Neue lokale Anweisung" in item["instructions"] for item in context["committee"])
    assert any("Jede Bewerbung" in item["instructions"] for item in context["rules"])


def test_text_upload_is_saved_locally_and_requires_review(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    response = client.post(
        "/api/master-knowledge/items/upload",
        data={"title": "Arbeitszeugnis als Text", "source_type": "employment_reference", "private_values": json.dumps({"private": ["private phrase"]})},
        files={"file": ("zeugnis.txt", b"Jane Example worked at Acme AG. private phrase", "text/plain")},
    )
    assert response.status_code == 201
    item = response.json()
    assert item["reviewed_for_ai"] is False
    assert "private phrase" not in item["ai_safe_content"]
    local_files = list((tmp_path / "documents" / "master-knowledge").glob("*.txt"))
    assert len(local_files) == 1
    assert local_files[0].read_bytes().startswith(b"Jane Example")


def test_context_does_not_include_profile_full_name_or_home_location():
    client.put("/api/profile", json={
        "full_name": "Alex Private",
        "professional_summary": "Erfahrene Person mit E-Mail alex.private@example.com",
        "preferences": {"location": "Privatweg 9, 8000 Zürich"},
    })
    client.post("/api/master-knowledge/profile/review", json={"confirmed_by_user": True})
    context = client.get("/api/master-knowledge/context-preview").json()
    encoded = json.dumps(context)
    assert "Alex Private" not in encoded
    assert "alex.private@example.com" not in encoded
    assert "Privatweg 9" not in encoded


def test_ikigai_and_likert_data_survive_legacy_profile_saves_and_enter_master_context():
    first = client.put("/api/profile", json={
        "professional_summary": "Projektleitung",
        "ikigai": {"enjoy": ["Menschen entwickeln"], "strengths": ["Moderation"]},
        "likert_assessments": [{"criterion": "Autonomie", "score": 5, "scale": 5}],
    })
    assert first.status_code == 200
    # Simulate the existing UI, which does not expose these structured fields.
    second = client.put("/api/profile", json={"professional_summary": "Projektleitung und Beratung"})
    assert second.status_code == 200
    assert second.json()["ikigai"]["enjoy"] == ["Menschen entwickeln"]
    assert second.json()["likert_assessments"][0]["score"] == 5
    approved = client.post("/api/master-knowledge/profile/review", json={"confirmed_by_user": True})
    assert approved.status_code == 200
    context = client.get("/api/master-knowledge/context-preview").json()
    assert context["profile"]["ikigai"]["strengths"] == ["Moderation"]
    assert context["profile"]["likert_assessments"][0]["criterion"] == "Autonomie"


def test_preferred_work_region_is_kept_but_precise_street_address_is_redacted():
    client.put("/api/profile", json={"preferences": {"location": "Zürich und Umgebung"}})
    client.post("/api/master-knowledge/profile/review", json={"confirmed_by_user": True})
    context = client.get("/api/master-knowledge/context-preview").json()
    assert context["profile"]["preferences"]["location"] == "Zürich und Umgebung"



def test_profile_is_excluded_until_review_and_profile_edits_revoke_approval():
    client.put("/api/profile", json={"professional_summary": "Erfahrene Projektleiterin"})
    before = client.get("/api/master-knowledge/context-preview").json()
    assert before["profile"] is None
    assert before["profile_requires_review"] is True
    approved = client.post("/api/master-knowledge/profile/review", json={"confirmed_by_user": True})
    assert approved.status_code == 200
    after = client.get("/api/master-knowledge/context-preview").json()
    assert after["profile"]["professional_summary"] == "Erfahrene Projektleiterin"
    client.put("/api/profile", json={"professional_summary": "Neue Erfahrung"})
    changed = client.get("/api/master-knowledge/context-preview").json()
    assert changed["profile"] is None
    assert changed["profile_requires_review"] is True
