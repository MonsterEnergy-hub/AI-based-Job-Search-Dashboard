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
    previous = app.dependency_overrides.get(get_db)
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = override_get_db
    yield
    if previous is None:
        app.dependency_overrides.pop(get_db, None)
    else:
        app.dependency_overrides[get_db] = previous


def create_completed_profile():
    response = client.put("/api/profile", json={
        "full_name": "Private Person",
        "professional_summary": "Senior project manager with transformation experience.",
        "work_history": [{"employer": "Acme AG", "role": "Project Lead"}],
        "education": [{"degree": "MSc Management"}],
        "skills": [{"name": "Facilitation"}],
        "ikigai": {
            "interview": {
                "completed": True,
                "current_step": 49,
                "answers": {"q01": "Ich entwickle gerne neue Produkte.", "q02": "Ich verliere bei Strategiearbeit das Zeitgefühl."},
                "demographics": {"age_range": "40-49", "region": "Zürich", "life_context": "Betreuungspflichten"},
            }
        },
    })
    assert response.status_code == 200


def test_preview_includes_career_context_but_excludes_private_life_text():
    create_completed_profile()
    response = client.post("/api/ikigai/synthesis/preview", json={
        "provider": "openai", "model": "gpt-test-model",
    })
    assert response.status_code == 200
    result = response.json()
    encoded = str(result["payload"])
    assert "Private Person" not in encoded
    assert "40-49" in encoded
    assert "Zürich" in encoded
    assert "Betreuungspflichten" not in encoded
    assert "Acme AG" in encoded
    assert result["requires_manual_confirmation"] is True
    assert result["review_token"]
    assert any("Lebensumständen" in field or "Betreuungspflichten" in field for field in result["excluded_fields"])


def test_synthesis_requires_confirmation_and_is_single_use(monkeypatch):
    create_completed_profile()
    preview = client.post("/api/ikigai/synthesis/preview", json={
        "provider": "openai", "model": "gpt-test-model",
    }).json()
    called = {"value": False}

    async def fake_synthesis(provider, model, payload):
        called["value"] = True
        encoded = str(payload)
        assert "Private Person" not in encoded
        assert "Betreuungspflichten" not in encoded
        assert "Zürich" in encoded
        return {
            "executive_summary": "Du verbindest Strategie und Gestaltung.",
            "recurring_patterns": [],
            "four_perspectives": {"love": "Strategie", "good_at": "Moderation", "world_needs": "Transformation", "paid_for": "Projektleitung"},
            "tensions_and_questions": [],
            "career_directions": [{"title": "Product Strategy", "rationale": "Test", "role_examples": ["Product Manager"], "industries": ["Tech"], "fit_signals": [], "gaps_and_uncertainties": [], "30_day_experiment": "Drei Gespräche führen"}],
            "work_environment": ["Autonomie"],
            "non_negotiables": ["Respekt"],
            "next_steps": ["Informationsgespräche führen"],
            "confidence": "medium",
            "_usage": None,
        }

    monkeypatch.setattr("app.api.routes.ikigai.synthesize_with_provider", fake_synthesis)
    url = "/api/ikigai/synthesis/run"
    denied = client.post(url, json={
        "provider": "openai", "model": "gpt-test-model",
        "review_token": preview["review_token"], "confirmed_by_user": False,
    })
    assert denied.status_code == 400
    assert called["value"] is False

    approved = client.post(url, json={
        "provider": "openai", "model": "gpt-test-model",
        "review_token": preview["review_token"], "confirmed_by_user": True,
    })
    assert approved.status_code == 200
    assert approved.json()["synthesis"]["executive_summary"] == "Du verbindest Strategie und Gestaltung."
    assert called["value"] is True
    versions = client.get("/api/profile/versions").json()
    assert any(item["change_note"] == "Ikigai-KI-Synthese erstellt" for item in versions)

    replay = client.post(url, json={
        "provider": "openai", "model": "gpt-test-model",
        "review_token": preview["review_token"], "confirmed_by_user": True,
    })
    assert replay.status_code == 409


def test_changed_profile_invalidates_existing_preview():
    create_completed_profile()
    preview = client.post("/api/ikigai/synthesis/preview", json={
        "provider": "anthropic", "model": "claude-test-model",
    }).json()
    client.put("/api/profile", json={
        "full_name": "Private Person",
        "professional_summary": "Updated professional summary.",
        "ikigai": {
            "interview": {"completed": True, "answers": {"q01": "Neue Antwort"}}
        },
    })
    response = client.post("/api/ikigai/synthesis/run", json={
        "provider": "anthropic", "model": "claude-test-model",
        "review_token": preview["review_token"], "confirmed_by_user": True,
    })
    assert response.status_code == 409


def test_dashboard_chat_uses_only_explicit_chat_messages(monkeypatch):
    monkeypatch.setattr("app.api.routes.assistant.get_api_key", lambda provider: "ux-test-provider-key-not-real")
    captured = {"body": None, "called": False}

    async def fake_post(url, headers, body):
        captured["called"] = True
        captured["body"] = body
        assert url == "https://api.openai.com/v1/chat/completions"
        assert "career_profile" not in str(body)
        assert "ikigai_interview_answers" not in str(body)
        return {"choices": [{"message": {"content": "Lass uns deine beruflichen Ziele strukturieren."}}]}

    monkeypatch.setattr("app.api.routes.assistant.bounded_post", fake_post)
    monkeypatch.setattr("app.api.routes.assistant.record_usage", lambda *args, **kwargs: None)
    response = client.post("/api/assistant/chat", json={
        "provider": "openai",
        "model": "gpt-test-model",
        "messages": [{"role": "user", "content": "Hilf mir, meine nächsten Karriereschritte zu planen."}],
    })
    assert response.status_code == 200
    assert response.json()["answer"] == "Lass uns deine beruflichen Ziele strukturieren."
    assert response.json()["context_scope"] == "user_supplied_chat_messages_only"
    assert captured["called"] is True


def test_dashboard_chat_rejects_unconnected_provider(monkeypatch):
    monkeypatch.setattr("app.api.routes.assistant.get_api_key", lambda provider: None)
    response = client.post("/api/assistant/chat", json={
        "provider": "openai",
        "model": "gpt-test-model",
        "messages": [{"role": "user", "content": "Hallo"}],
    })
    assert response.status_code == 409


