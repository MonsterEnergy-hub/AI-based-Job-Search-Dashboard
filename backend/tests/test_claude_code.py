import asyncio
import json
import subprocess

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.main import app
from app.models.job import Job
from app.models.profile import CareerProfile, ProfileVersion
from app.services import claude_code
from app.services.dashboard_chat import parse_found_jobs

engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def override_get_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


client = TestClient(app)


@pytest.fixture(autouse=True)
def clean():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    claude_code._status_cache = None
    yield
    claude_code._status_cache = None


def fake_cli(monkeypatch, auth, answer="Hallo", calls=None):
    def run(arguments, **kwargs):
        if calls is not None:
            calls.append((arguments, kwargs))
        out = auth if arguments[1] == "auth" else {"type": "result", "is_error": False, "result": answer, "usage": {"input_tokens": 9, "output_tokens": 3}}
        return subprocess.CompletedProcess(arguments, 0, json.dumps(out), "")
    monkeypatch.setattr(claude_code.shutil, "which", lambda _: "/usr/bin/claude")
    monkeypatch.setattr(claude_code.subprocess, "run", run)


SUBSCRIPTION = {"loggedIn": True, "authMethod": "claude.ai", "subscriptionType": "pro"}


def profile(reviewed=True):
    db = TestingSession()
    db.add(CareerProfile(
        full_name="Erika Muster", professional_summary="Erika Muster leitet Projekte.", skills=["Projektleitung"],
        preferences={"target_roles": ["Projektleiterin"], "location": "Zürich"}, ai_reviewed_for_context=reviewed,
        ikigai={"interview": {"answers": {"q01": "Menschen"}, "demographics": {"life_context": "PRIVAT"}},
                "synthesis": {"result": {"career_directions": [{"title": "Bildung", "role_examples": ["Programmleiterin", "projektleiterin"]}]}}},
    ))
    db.commit()
    db.close()


def test_paid_credentials_never_reach_claude_code(monkeypatch):
    for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL", "CLAUDE_CODE_USE_BEDROCK"):
        monkeypatch.setenv(name, "x")
    calls = []
    fake_cli(monkeypatch, SUBSCRIPTION, calls=calls)
    asyncio.run(claude_code.complete("System", "geheimer Text", "haiku"))
    assert len(calls) == 2
    for arguments, kwargs in calls:
        assert not [key for key in kwargs["env"] if key.startswith(("ANTHROPIC_", "CLAUDE_CODE_USE_"))]
        assert "geheimer Text" not in " ".join(arguments)


@pytest.mark.parametrize("auth", [{"loggedIn": False}, {"loggedIn": True, "authMethod": "api_key"}, {**SUBSCRIPTION, "apiKeySource": "/login managed key"}, {**SUBSCRIPTION, "subscriptionType": None}, {}])
def test_without_subscription_login_nothing_is_sent(monkeypatch, auth):
    calls = []
    fake_cli(monkeypatch, auth, calls=calls)
    with pytest.raises(RuntimeError):
        asyncio.run(claude_code.complete("System", "Text", "haiku"))
    assert all(arguments[1] == "auth" for arguments, _ in calls)


def test_only_web_search_can_be_enabled():
    with pytest.raises(ValueError):
        asyncio.run(claude_code.complete("System", "Text", "haiku", tools=("Bash",)))


def test_json_fences_are_removed(monkeypatch):
    fake_cli(monkeypatch, SUBSCRIPTION, answer='```json\n{"a": 1}\n```')
    result = asyncio.run(claude_code.complete("System", "Text", "haiku"))
    assert json.loads(result["content"][0]["text"]) == {"a": 1}


def test_chat_sends_rules_but_profile_only_after_review(monkeypatch):
    profile()
    sent = {}

    async def complete(system, user, model, **_):
        sent.update(system=system, user=user)
        return {"content": [{"type": "text", "text": "Antwort"}], "usage": {}}
    monkeypatch.setattr(claude_code, "complete", complete)
    body = {"provider": "claude_code", "model": "sonnet", "messages": [{"role": "user", "content": "Ich bin Erika Muster"}]}
    assert client.post("/api/assistant/chat", json=body).status_code == 200
    assert "Master-Regeln" in sent["system"] and "Projektleitung" not in sent["user"]
    assert "Erika Muster" not in sent["user"]

    preview = client.get("/api/assistant/context").json()
    assert "Erika" not in json.dumps(preview) and "PRIVAT" not in json.dumps(preview)
    assert client.post("/api/assistant/chat", json={**body, "context_digest": preview["digest"]}).status_code == 200
    assert "Projektleitung" in sent["user"]
    assert client.post("/api/assistant/chat", json={**body, "context_digest": "0" * 64}).status_code == 409


def test_unreviewed_profile_is_never_offered():
    profile(reviewed=False)
    assert client.get("/api/assistant/context").json()["available"] is False


def test_job_search_imports_unverified_hits_without_category(monkeypatch):
    profile()
    hit = {"title": "Projektleiterin", "company": "Beispiel AG", "url": "https://beispiel.ch/jobs/1", "score": 8, "company_summary": "Bildung", "job_summary": "Leitung"}
    calls = []
    fake_cli(monkeypatch, SUBSCRIPTION, answer=json.dumps({"jobs": [hit, {**hit, "url": "javascript:alert(1)"}, {**hit, "score": 99}]}), calls=calls)
    digest = client.get("/api/assistant/context").json()["digest"]
    first = client.post("/api/assistant/job-search", json={"query": "Projektleitung Zürich", "context_digest": digest})
    assert first.status_code == 200, first.text
    assert first.json()["new"] == 1
    assert calls[-1][0][-2:] == ["--allowedTools", "WebSearch"]
    again = client.post("/api/assistant/job-search", json={"query": "Projektleitung Zürich", "context_digest": digest}).json()
    assert (again["new"], again["known"]) == (0, 1)
    db = TestingSession()
    job = db.scalar(select(Job))
    assert (job.verification_status, job.ai_fit_score, job.user_rating) == ("Unverifiziert", 8, None)
    db.close()
    assert client.get("/api/applications").json() == []


def test_unusable_search_answer_is_reported():
    with pytest.raises(RuntimeError):
        parse_found_jobs("Leider nichts gefunden")


def test_search_terms_are_local_and_deduplicated():
    assert client.get("/api/ikigai/search-terms").json() == {"terms": [], "location": ""}
    profile()
    assert client.get("/api/ikigai/search-terms").json() == {"terms": ["Projektleiterin", "Programmleiterin"], "location": "Zürich"}


def test_deleting_ikigai_also_clears_history_and_approval():
    profile()
    client.put("/api/profile", json={"professional_summary": "Neu"})
    assert client.delete("/api/ikigai").status_code == 204
    db = TestingSession()
    row = db.scalar(select(CareerProfile))
    assert row.ikigai == {} and row.professional_summary == "Neu" and not row.ai_reviewed_for_context
    assert all(not version.snapshot["ikigai"] for version in db.scalars(select(ProfileVersion)))
    db.close()


def test_edited_prompt_becomes_a_new_version():
    profile()
    first = client.post("/api/search-prompts", json={"prompt_text": "Mein eigener Master-Prompt"}).json()
    second = client.post("/api/search-prompts", json={"prompt_text": "Mein zweiter Master-Prompt"}).json()
    assert (first["version"], second["version"]) == (1, 2)


def test_version_b_export_is_redacted_and_needs_approval():
    assert client.get("/api/assistant/version-b-export").status_code == 409
    profile()
    text = client.get("/api/assistant/version-b-export").text
    assert "Erika" not in text and "PRIVAT" not in text and "Projektleitung" in text


def test_own_master_rule_can_be_added_and_reaches_the_chat():
    created = client.post("/api/master-knowledge/rules", json={"title": "Pensum", "instructions": "Nur Stellen ab 80 Prozent zeigen."})
    assert created.status_code == 201
    rules = client.get("/api/master-knowledge").json()["rules"]
    assert any(rule["title"] == "Pensum" for rule in rules)


def test_rating_a_job_keeps_the_approval_but_profile_changes_do_not(monkeypatch):
    profile()
    digest = client.get("/api/assistant/context").json()["digest"]
    hit = {"title": "Projektleiterin", "company": "Beispiel AG", "url": "https://beispiel.ch/jobs/1", "score": 8}
    calls = []
    fake_cli(monkeypatch, SUBSCRIPTION, answer=json.dumps({"jobs": [hit]}), calls=calls)
    body = {"query": "Projektleitung", "context_digest": digest}
    job_id = client.post("/api/assistant/job-search", json=body).json()["job_ids"][0]
    client.patch(f"/api/jobs/{job_id}/ratings", json={"ai_fit_score": 8, "user_rating": 5})
    assert client.post("/api/assistant/job-search", json=body).status_code == 200
    sent = calls[-1][1]["input"]
    assert "persoenlich_1_5" in sent and "Beispiel AG" in sent
    client.put("/api/profile", json={"professional_summary": "Etwas ganz anderes"})
    client.post("/api/master-knowledge/profile/review", json={"confirmed_by_user": True})
    assert client.post("/api/assistant/job-search", json=body).status_code == 409


@pytest.mark.parametrize("region,expected", [("Zürich und Umgebung", "Zürich"), ("Basel, Bern", "Basel"), ("St. Gallen", "St. Gallen"), ("", "")])
def test_region_from_questionnaire_is_used_for_search(region, expected):
    db = TestingSession()
    db.add(CareerProfile(ai_reviewed_for_context=True, ikigai={"interview": {"demographics": {"region": region}}}))
    db.commit()
    db.close()
    assert client.get("/api/ikigai/search-terms").json()["location"] == expected
    assert client.get("/api/assistant/context").json()["context"]["praeferenzen"].get("location", "") == expected
