import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.main import app

engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
client = TestClient(app)


def override_get_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def isolate_database():
    previous = app.dependency_overrides.get(get_db)
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = override_get_db
    yield
    if previous is None:
        app.dependency_overrides.pop(get_db, None)
    else:
        app.dependency_overrides[get_db] = previous


def create_cv():
    response = client.post("/api/master-knowledge/items", json={
        "title": "CV Marketing",
        "source_type": "cv",
        "content": "Alex Example | Marketing Manager at Acme AG. Built campaign strategy and led a team of five. Contact alex.private@example.com.",
    })
    assert response.status_code == 201
    item = response.json()
    assert client.post(f"/api/master-knowledge/items/{item['id']}/review", json={"confirmed_by_user": True}).status_code == 200
    return item


def preview_for(item):
    return client.post("/api/cv-optimization/preview", json={
        "source_item_id": item["id"],
        "target_role": "Senior Marketing Manager",
        "target_job_description": "Lead brand strategy and cross-functional teams.",
        "provider": "openai",
        "model": "gpt-test-model",
        "manual_name": "Alex Example",
    })


def test_preview_redacts_pii_and_keeps_cv_language_and_work_facts():
    item = create_cv()
    response = preview_for(item)
    assert response.status_code == 200
    payload = response.json()
    encoded = str(payload["payload"])
    assert "alex.private@example.com" not in encoded
    assert "Alex Example" not in encoded
    assert "Built campaign strategy" in encoded
    assert payload["payload"]["language_policy"] == "same_as_source_cv; no_translation"
    assert payload["review_token"]
    assert payload["requires_manual_confirmation"] is True


def test_cv_run_requires_confirmation_and_exact_single_use_review(monkeypatch):
    item = create_cv()
    preview = preview_for(item).json()
    called = {"value": False}

    async def fake_optimize(provider, model, payload):
        called["value"] = True
        encoded = str(payload)
        assert "Alex Example" not in encoded
        assert "alex.private@example.com" not in encoded
        return {
            "summary": "Der Lebenslauf enthält belegbare Marketing- und Führungserfahrung.",
            "suggestions": [{
                "section": "Berufserfahrung",
                "original_text": "Built campaign strategy",
                "proposed_text": "Developed a campaign strategy and led a five-person team.",
                "rationale": "Die Formulierung verbindet Strategie und Führung.",
                "evidence": ["Built campaign strategy", "led a team of five"],
            }],
        }

    monkeypatch.setattr("app.api.routes.cv_optimization.optimize_cv_with_provider", fake_optimize)
    base = {
        "source_item_id": item["id"], "target_role": "Senior Marketing Manager",
        "target_job_description": "Lead brand strategy and cross-functional teams.",
        "provider": "openai", "model": "gpt-test-model",
        "manual_name": "Alex Example", "review_token": preview["review_token"],
    }
    denied = client.post("/api/cv-optimization/run", json={**base, "confirmed_by_user": False})
    assert denied.status_code == 400
    assert called["value"] is False

    stale = client.post("/api/cv-optimization/run", json={**base, "target_role": "Different role", "confirmed_by_user": True})
    assert stale.status_code == 409
    assert called["value"] is False

    approved = client.post("/api/cv-optimization/run", json={**base, "confirmed_by_user": True})
    assert approved.status_code == 200
    draft = approved.json()
    assert draft["target_role"] == "Senior Marketing Manager"
    assert len(draft["suggestions"]) == 1
    assert called["value"] is True

    replay = client.post("/api/cv-optimization/run", json={**base, "confirmed_by_user": True})
    assert replay.status_code == 409


def test_cv_optimization_rejects_unreviewed_or_inactive_source():
    response = client.post("/api/master-knowledge/items", json={
        "title": "Unreviewed CV", "source_type": "cv", "content": "Project manager with team leadership experience.",
    })
    item = response.json()
    payload = {
        "source_item_id": item["id"], "target_role": "Project Manager",
        "provider": "openai", "model": "gpt-test-model",
    }
    assert client.post("/api/cv-optimization/preview", json=payload).status_code == 409
    client.post(f"/api/master-knowledge/items/{item['id']}/review", json={"confirmed_by_user": True})
    client.patch(f"/api/master-knowledge/items/{item['id']}/active", json={"active": False})
    assert client.post("/api/cv-optimization/preview", json=payload).status_code == 409


def test_cv_draft_edits_are_saved_locally(monkeypatch):
    item = create_cv()
    preview = preview_for(item).json()

    async def fake_optimize(provider, model, payload):
        return {"summary": "Original", "suggestions": [{
            "section": "Profil", "original_text": "Marketing Manager",
            "proposed_text": "Marketing Manager with strategy experience",
            "rationale": "Belegbare Schärfung.", "evidence": ["Marketing Manager at Acme AG"],
        }]}

    monkeypatch.setattr("app.api.routes.cv_optimization.optimize_cv_with_provider", fake_optimize)
    result = client.post("/api/cv-optimization/run", json={
        "source_item_id": item["id"], "target_role": "Senior Marketing Manager",
        "target_job_description": "Lead brand strategy and cross-functional teams.",
        "provider": "openai", "model": "gpt-test-model", "manual_name": "Alex Example",
        "review_token": preview["review_token"], "confirmed_by_user": True,
    })
    assert result.status_code == 200
    draft = result.json()
    updated = client.put(f"/api/cv-optimization/drafts/{draft['id']}", json={
        "summary": "Manuell angepasst",
        "suggestions": [{**draft["suggestions"][0], "proposed_text": "Meine geprüfte Formulierung"}],
    })
    assert updated.status_code == 200
    assert updated.json()["suggestions"][0]["proposed_text"] == "Meine geprüfte Formulierung"
    assert client.get("/api/cv-optimization/drafts").json()[0]["summary"] == "Manuell angepasst"


def test_cv_preview_fails_closed_without_explicit_local_identity_values():
    response = client.post("/api/master-knowledge/items", json={
        "title": "CV ohne lokale Identitätszuordnung",
        "source_type": "cv",
        "content": "Marketing Manager at Acme AG. Built campaign strategy.",
    })
    item = response.json()
    assert client.post(f"/api/master-knowledge/items/{item['id']}/review", json={"confirmed_by_user": True}).status_code == 200
    preview = client.post("/api/cv-optimization/preview", json={
        "source_item_id": item["id"], "target_role": "Marketing Manager",
        "provider": "openai", "model": "gpt-test-model",
    })
    assert preview.status_code == 409
    assert "vollständigen Namen" in preview.json()["detail"]


def test_provider_service_rejects_evidence_taken_only_from_job_ad(monkeypatch):
    import asyncio
    import json
    from app.services import cv_optimization

    monkeypatch.setattr(cv_optimization, "get_api_key", lambda provider: "test-api-key")

    async def fake_post(url, headers, body):
        return {"mock": True}

    monkeypatch.setattr(cv_optimization, "_bounded_post", fake_post)
    monkeypatch.setattr(cv_optimization, "_response_text", lambda provider, response: json.dumps({
        "summary": "Optimierung",
        "suggestions": [{
            "section": "Erfahrung", "original_text": "",
            "proposed_text": "Steigerte den Umsatz um 80 Prozent.",
            "rationale": "Passt zur Zielrolle.",
            "evidence": ["Steigerte den Umsatz um 80 Prozent"],
        }],
    }))
    payload = {
        "source_cv": {"content": "Marketing Manager with campaign experience."},
        "career_master_context": {"knowledge": []},
        "target_job_description": "The successful candidate will have increased revenue by 80 percent.",
    }
    with pytest.raises(RuntimeError, match="nicht belegbare Zitate"):
        asyncio.run(cv_optimization.optimize_cv_with_provider("openai", "gpt-test-model", payload))


def test_docx_export_applies_selected_suggestions_and_restores_pii_only_after_explicit_confirmation(monkeypatch):
    import io
    import zipfile
    import xml.etree.ElementTree as ET

    def extract_docx_text(content):
        with zipfile.ZipFile(io.BytesIO(content)) as package:
            root = ET.fromstring(package.read("word/document.xml"))
        return "\\n".join(node.text or "" for node in root.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t"))

    item = create_cv()
    preview = preview_for(item).json()

    async def fake_optimize(provider, model, payload):
        return {"summary": "Belegbare Marketing-Erfahrung.", "suggestions": [{
            "section": "Berufserfahrung",
            "original_text": "Built campaign strategy",
            "proposed_text": "Developed a measurable campaign strategy",
            "rationale": "Klarere, aktive Formulierung.",
            "evidence": ["Built campaign strategy", "led a team of five"],
        }]}

    monkeypatch.setattr("app.api.routes.cv_optimization.optimize_cv_with_provider", fake_optimize)
    created = client.post("/api/cv-optimization/run", json={
        "source_item_id": item["id"],
        "target_role": "Senior Marketing Manager",
        "target_job_description": "Lead brand strategy and cross-functional teams.",
        "provider": "openai",
        "model": "gpt-test-model",
        "manual_name": "Alex Example",
        "review_token": preview["review_token"],
        "confirmed_by_user": True,
    })
    assert created.status_code == 200
    draft_id = created.json()["id"]

    export_preview = client.get(f"/api/cv-optimization/drafts/{draft_id}/export-preview")
    assert export_preview.status_code == 200
    preview_data = export_preview.json()
    assert preview_data["can_restore_private_data"] is True
    placeholders = {entry["placeholder"] for entry in preview_data["placeholders"]}
    assert "[NAME_1]" in placeholders
    assert "[EMAIL_1]" in placeholders
    assert "Alex Example" not in str(preview_data)
    assert "alex.private@example.com" not in str(preview_data)

    protected = client.post(f"/api/cv-optimization/drafts/{draft_id}/export", json={
        "accepted_suggestion_indices": [0],
        "restore_private_data": False,
        "confirmed_by_user": True,
    })
    assert protected.status_code == 200
    protected_text = extract_docx_text(protected.content)
    assert "Developed a measurable campaign strategy" in protected_text
    assert "[NAME_1]" in protected_text
    assert "[EMAIL_1]" in protected_text
    assert "Alex Example" not in protected_text
    assert "alex.private@example.com" not in protected_text

    denied = client.post(f"/api/cv-optimization/drafts/{draft_id}/export", json={
        "accepted_suggestion_indices": [0],
        "restore_private_data": True,
        "confirmed_by_user": True,
        "confirmed_private_data_restore": False,
    })
    assert denied.status_code == 400

    restored = client.post(f"/api/cv-optimization/drafts/{draft_id}/export", json={
        "accepted_suggestion_indices": [0],
        "restore_private_data": True,
        "confirmed_by_user": True,
        "confirmed_private_data_restore": True,
    })
    assert restored.status_code == 200
    restored_text = extract_docx_text(restored.content)
    assert "Developed a measurable campaign strategy" in restored_text
    assert "Alex Example" in restored_text
    assert "alex.private@example.com" in restored_text
    assert "[NAME_1]" not in restored_text
    assert "[EMAIL_1]" not in restored_text


def test_docx_export_requires_explicit_export_confirmation():
    response = client.post("/api/cv-optimization/drafts/not-a-real-draft/export", json={
        "accepted_suggestion_indices": [],
        "restore_private_data": False,
        "confirmed_by_user": False,
    })
    assert response.status_code == 400


def test_existing_cv_draft_database_gets_export_columns():
    from sqlalchemy import create_engine, inspect, text
    from app.db.migrations import ensure_cv_optimization_columns

    legacy_engine = create_engine("sqlite://")
    with legacy_engine.begin() as connection:
        connection.execute(text("CREATE TABLE cv_optimization_drafts (id VARCHAR(36) PRIMARY KEY)"))
    ensure_cv_optimization_columns(legacy_engine)
    columns = {column["name"] for column in inspect(legacy_engine).get_columns("cv_optimization_drafts")}
    assert "export_source_content" in columns
    assert "private_placeholder_map" in columns
    legacy_engine.dispose()


def test_legacy_drafts_without_redacted_export_snapshot_are_blocked():
    from app.models.cv_optimization import CVOptimizationDraft

    item = create_cv()
    db = TestingSession()
    try:
        draft = CVOptimizationDraft(
            source_item_id=item["id"],
            source_title=item["title"],
            target_role="Marketing Manager",
            provider="openai",
            model="gpt-test-model",
            summary="Legacy draft",
            suggestions=[],
        )
        db.add(draft)
        db.commit()
        draft_id = draft.id
    finally:
        db.close()

    response = client.get(f"/api/cv-optimization/drafts/{draft_id}/export-preview")
    assert response.status_code == 409
    assert "ältere Entwurf" in response.json()["detail"]
