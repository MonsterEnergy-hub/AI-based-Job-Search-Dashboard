import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.job import Job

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


def create_job():
    response = client.post("/api/jobs/import", json={
        "company_name": "Acme AG",
        "title": "Senior Project Manager",
        "original_url": "https://example.com/jobs/project-manager",
        "description": "Lead cross-functional projects. Required: stakeholder management, budgeting and team leadership.",
        "requirements": ["Project management", "Stakeholder communication"],
        "responsibilities": ["Lead projects", "Manage budgets"],
        "location": "Zürich",
    })
    assert response.status_code == 201
    return response.json()


def test_preview_redacts_personal_identifiers_and_keeps_professional_facts():
    client.put("/api/profile", json={
        "full_name": "Jane Example",
        "professional_summary": "Senior project leader. Contact jane.private@example.com",
        "work_history": [{"employer": "Acme AG", "role": "Project Lead"}],
        "ikigai": {"strengths": ["Moderation"]},
        "likert_assessments": [{"criterion": "Autonomy", "score": 5, "scale": 5}],
    })
    assert client.post("/api/master-knowledge/profile/review", json={"confirmed_by_user": True}).status_code == 200
    job = create_job()
    response = client.post(f"/api/jobs/{job['id']}/ai-evaluation/preview", json={
        "provider": "openai", "model": "gpt-test-model",
    })
    assert response.status_code == 200
    encoded = str(response.json()["payload"])
    assert "Jane Example" not in encoded
    assert "jane.private@example.com" not in encoded
    assert "Acme AG" in encoded
    assert response.json()["requires_manual_confirmation"] is True
    assert response.json()["review_digest"]


def test_evaluation_requires_explicit_confirmation_and_unchanged_preview(monkeypatch):
    client.put("/api/profile", json={
        "full_name": "Jane Example",
        "professional_summary": "Senior project leader. Contact jane.private@example.com",
        "work_history": [{"employer": "Acme AG", "role": "Project Lead"}],
    })
    assert client.post("/api/master-knowledge/profile/review", json={"confirmed_by_user": True}).status_code == 200
    job = create_job()
    preview = client.post(f"/api/jobs/{job['id']}/ai-evaluation/preview", json={
        "provider": "openai", "model": "gpt-test-model",
    }).json()
    called = {"value": False}

    async def fake_evaluate(provider, model, payload):
        called["value"] = True
        assert provider == "openai"
        assert "Acme AG" in str(payload)
        assert "Jane Example" not in str(payload)
        assert "jane.private@example.com" not in str(payload)
        return {
            "score": 8,
            "company_fit_score": 4, "job_fit_score": 5, "ikigai_fit_score": 4,
            "company_fit_rationale": "Belegte Unternehmensdaten.", "job_fit_rationale": "Aufgaben passen.", "ikigai_fit_rationale": "Interessen passen.", "search_criterion_scores": {"ikigai": 4, "skills": 5, "culture": 4, "salary": 3, "location": 3, "work_model": 4, "industry": 4, "growth": 4},
            "rationale": "Starke belegte Passung.",
            "strengths": ["Projektleitung"],
            "gaps": [],
            "risks": [],
            "evidence": ["Lead cross-functional projects."],
            "unknowns": ["Budgetgrösse"],
            "recommendation": "Bewerbung prüfen.",
            "confidence": "medium",
        }

    monkeypatch.setattr("app.api.routes.job_evaluation.evaluate_with_provider", fake_evaluate)
    url = f"/api/jobs/{job['id']}/ai-evaluation"
    payload = {"provider": "openai", "model": "gpt-test-model", "review_token": preview["review_token"], "confirmed_by_user": False}
    denied = client.post(url, json=payload)
    assert denied.status_code == 400
    assert called["value"] is False

    changed = {**payload, "confirmed_by_user": True, "review_token": "0" * 64}
    stale = client.post(url, json=changed)
    assert stale.status_code == 409
    assert called["value"] is False

    approved = {**payload, "confirmed_by_user": True}
    result = client.post(url, json=approved)
    assert result.status_code == 200
    assert result.json()["ai_fit_score"] == 8
    assert result.json()["ai_fit_details"]["company_fit_score"] == 4
    assert result.json()["ai_fit_details"]["job_fit_score"] == 5
    assert result.json()["ai_fit_details"]["ikigai_fit_score"] == 4
    assert result.json()["user_rating"] is None
    assert called["value"] is True
    replay = client.post(url, json=approved)
    assert replay.status_code == 409


def test_evaluation_preserves_personal_rating(monkeypatch):
    client.put("/api/profile", json={"professional_summary": "Experienced project manager", "skills": ["Project leadership"]})
    assert client.post("/api/master-knowledge/profile/review", json={"confirmed_by_user": True}).status_code == 200
    job = create_job()
    client.patch(f"/api/jobs/{job['id']}/ratings", json={"ai_fit_score": None, "user_rating": 5})
    preview = client.post(f"/api/jobs/{job['id']}/ai-evaluation/preview", json={
        "provider": "gemini", "model": "gemini-test-model",
    }).json()

    async def fake_evaluate(provider, model, payload):
        return {
            "score": 7, "company_fit_score": 3, "job_fit_score": 4, "ikigai_fit_score": 4,
            "company_fit_rationale": "Teilweise belegt.", "job_fit_rationale": "Gute Aufgabenpassung.", "ikigai_fit_rationale": "Gute Wertepassung.", "search_criterion_scores": {"ikigai": 4, "skills": 4, "culture": 3, "salary": 3, "location": 3, "work_model": 4, "industry": 4, "growth": 4}, "rationale": "Gute Passung.", "strengths": [], "gaps": [],
            "risks": [], "evidence": [], "unknowns": [], "recommendation": "Weiter prüfen.",
            "confidence": "low",
        }

    monkeypatch.setattr("app.api.routes.job_evaluation.evaluate_with_provider", fake_evaluate)
    result = client.post(f"/api/jobs/{job['id']}/ai-evaluation", json={
        "provider": "gemini", "model": "gemini-test-model",
        "review_token": preview["review_token"], "confirmed_by_user": True,
    })
    assert result.status_code == 200
    assert result.json()["ai_fit_score"] == 7
    assert result.json()["user_rating"] == 5


def test_existing_profile_requires_manual_review_before_scoring():
    client.put("/api/profile", json={"full_name": "Private Person", "professional_summary": "Project manager"})
    job = create_job()
    preview = client.post(f"/api/jobs/{job['id']}/ai-evaluation/preview", json={
        "provider": "anthropic", "model": "claude-test-model",
    })
    assert preview.status_code == 200
    assert preview.json()["profile_review_required"] is True
    assert "Private Person" not in str(preview.json()["payload"])
    assert client.post(f"/api/jobs/{job['id']}/ai-evaluation", json={
        "provider": "anthropic", "model": "claude-test-model",
        "review_token": "0" * 48, "confirmed_by_user": True,
    }).status_code == 409



def test_previous_personal_ratings_are_available_as_preference_feedback():
    previous = create_job()
    client.patch(f"/api/jobs/{previous['id']}/ratings", json={"ai_fit_score": 9, "user_rating": 2})
    current = client.post("/api/jobs/import", json={
        "company_name": "Other AG",
        "title": "Business Analyst",
        "original_url": "https://example.com/jobs/business-analyst",
        "description": "Analyse business processes and support stakeholders.",
    }).json()
    preview = client.post(f"/api/jobs/{current['id']}/ai-evaluation/preview", json={
        "provider": "openai", "model": "gpt-test-model",
    }).json()
    feedback = preview["payload"]["previous_job_feedback"]
    assert any(item["personal_rating_1_to_5"] == 2 and item["ai_fit_score_1_to_10"] == 9 for item in feedback)
    assert any(item["company_fit_score_1_to_5"] is None and item["job_fit_score_1_to_5"] is None for item in feedback)
    assert preview["career_context_required"] is True
    assert preview["review_token"] is None



def test_no_approved_career_context_blocks_scoring():
    job = create_job()
    preview = client.post(f"/api/jobs/{job['id']}/ai-evaluation/preview", json={
        "provider": "openai", "model": "gpt-test-model",
    })
    assert preview.status_code == 200
    assert preview.json()["career_context_required"] is True
    assert preview.json()["review_token"] is None
    response = client.post(f"/api/jobs/{job['id']}/ai-evaluation", json={
        "provider": "openai", "model": "gpt-test-model",
        "review_token": "0" * 48, "confirmed_by_user": True,
    })
    assert response.status_code == 409



def test_manual_private_values_are_redacted_locally_and_not_returned():
    client.put("/api/profile", json={
        "full_name": "Alex Profile",
        "professional_summary": "Professional background. Internal note: Jordan Private.",
    })
    assert client.post("/api/master-knowledge/profile/review", json={"confirmed_by_user": True}).status_code == 200
    job = create_job()
    response = client.post(f"/api/jobs/{job['id']}/ai-evaluation/preview", json={
        "provider": "openai",
        "model": "gpt-test-model",
        "manual_private_values": ["Jordan Private"],
    })
    assert response.status_code == 200
    encoded = str(response.json()["payload"])
    assert "Jordan Private" not in encoded
    assert "[MANUAL_PERSONAL_1]" in encoded
    assert "Jordan Private" not in str(response.json())
    assert any(item["category"] == "manual_personal" for item in response.json()["findings"])


def test_manual_private_values_are_reapplied_before_provider_call(monkeypatch):
    client.put("/api/profile", json={
        "full_name": "Alex Profile",
        "professional_summary": "Experienced project leader. Internal note: Jordan Private.",
    })
    assert client.post("/api/master-knowledge/profile/review", json={"confirmed_by_user": True}).status_code == 200
    job = create_job()
    manual_values = ["Jordan Private"]
    preview = client.post(f"/api/jobs/{job['id']}/ai-evaluation/preview", json={
        "provider": "openai", "model": "gpt-test-model",
        "manual_private_values": manual_values,
    }).json()
    called = {"value": False}

    async def fake_evaluate(provider, model, payload):
        called["value"] = True
        encoded = str(payload)
        assert "Jordan Private" not in encoded
        assert "[MANUAL_PERSONAL_1]" in encoded
        return {
            "score": 6, "company_fit_score": 3, "job_fit_score": 4, "ikigai_fit_score": 3,
            "company_fit_rationale": "Wenig Unternehmensdaten.", "job_fit_rationale": "Teilweise passende Erfahrung.", "ikigai_fit_rationale": "Teilweise belegte Wertepassung.", "search_criterion_scores": {"ikigai": 3, "skills": 4, "culture": 3, "salary": 3, "location": 3, "work_model": 3, "industry": 3, "growth": 3}, "rationale": "Teilweise passende belegte Erfahrung.",
            "strengths": ["Projektleitung"], "gaps": [], "risks": [],
            "evidence": ["Experienced project leader."], "unknowns": [],
            "recommendation": "Weitere Anforderungen prüfen.", "confidence": "medium",
        }

    monkeypatch.setattr("app.api.routes.job_evaluation.evaluate_with_provider", fake_evaluate)
    url = f"/api/jobs/{job['id']}/ai-evaluation"
    changed = client.post(url, json={
        "provider": "openai", "model": "gpt-test-model",
        "manual_private_values": ["Different Private Value"],
        "review_token": preview["review_token"], "confirmed_by_user": True,
    })
    assert changed.status_code == 409
    assert called["value"] is False

    result = client.post(url, json={
        "provider": "openai", "model": "gpt-test-model",
        "manual_private_values": manual_values,
        "review_token": preview["review_token"], "confirmed_by_user": True,
    })
    assert result.status_code == 200
    assert result.json()["ai_fit_score"] == 6
    assert called["value"] is True


def test_weighted_job_ranking_uses_persistent_search_weights():
    client.put("/api/profile", json={
        "professional_summary": "Product and project leader",
        "preferences": {"search_weights": {"ikigai": 5, "skills": 1, "culture": 3, "salary": 3, "location": 3, "work_model": 3, "industry": 3, "growth": 3}},
    })
    first = create_job()
    second = client.post("/api/jobs/import", json={
        "company_name": "Beta AG",
        "title": "Product Operations Lead",
        "original_url": "https://example.com/jobs/product-operations",
        "description": "Coordinate product operations and stakeholders.",
    }).json()
    db = TestingSession()
    try:
        job_a = db.get(Job, first["id"])
        job_b = db.get(Job, second["id"])
        job_a.ai_fit_details = {"search_criterion_scores": {"ikigai": 5, "skills": 1, "culture": 3, "salary": 3, "location": 3, "work_model": 3, "industry": 3, "growth": 3}}
        job_b.ai_fit_details = {"search_criterion_scores": {"ikigai": 1, "skills": 5, "culture": 3, "salary": 3, "location": 3, "work_model": 3, "industry": 3, "growth": 3}}
        db.commit()
    finally:
        db.close()

    ranked = client.get("/api/jobs?sort_by=weighted_fit").json()
    assert ranked[0]["id"] == first["id"]
    assert ranked[0]["rank"] == 1
    assert ranked[0]["ranking_score"] > ranked[1]["ranking_score"]

    client.put("/api/profile", json={
        "professional_summary": "Product and project leader",
        "preferences": {"search_weights": {"ikigai": 1, "skills": 5, "culture": 3, "salary": 3, "location": 3, "work_model": 3, "industry": 3, "growth": 3}},
    })
    reranked = client.get("/api/jobs?sort_by=weighted_fit").json()
    assert reranked[0]["id"] == second["id"]
    assert reranked[0]["rank"] == 1


def test_preference_insights_need_repeated_high_and_low_ratings():
    criterion_keys = ("ikigai", "skills", "culture", "salary", "location", "work_model", "industry", "growth")
    jobs = []
    for index, rating in enumerate((5, 4, 1, 2)):
        item = client.post("/api/jobs/import", json={
            "company_name": f"Pattern {index} AG",
            "title": f"Role {index}",
            "original_url": f"https://example.com/pattern/{index}",
            "description": "Product strategy and stakeholder work.",
        }).json()
        client.patch(f"/api/jobs/{item['id']}/ratings", json={"ai_fit_score": None, "user_rating": rating})
        jobs.append((item["id"], rating))
    db = TestingSession()
    try:
        for job_id, rating in jobs:
            job = db.get(Job, job_id)
            base = 5 if rating >= 4 else 1
            job.ai_fit_details = {"search_criterion_scores": {key: base for key in criterion_keys}}
        db.commit()
    finally:
        db.close()
    result = client.get("/api/jobs/preferences/insights").json()
    assert result["ready"] is True
    assert result["high_rating_count"] == 2
    assert result["low_rating_count"] == 2
    assert result["suggested_weights"]["ikigai"] == 5
    assert result["insights"][0]["difference"] == 4
