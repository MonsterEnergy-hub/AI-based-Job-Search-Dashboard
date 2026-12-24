from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.services import ats_sources

engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base.metadata.create_all(bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


def test_identify_only_supported_https_ats_hosts():
    assert ats_sources.identify_source("https://jobs.ashbyhq.com/acme") == ("ashby", "acme")
    try:
        ats_sources.identify_source("https://example.com/careers")
    except ValueError:
        pass
    else:
        raise AssertionError("untrusted host should be rejected")


def test_import_public_greenhouse_jobs(monkeypatch):
    def fake_fetch(url):
        assert "boards-api.greenhouse.io/v1/boards/acme/jobs" in url
        return 200, {"jobs": [{
            "title": "Operations Manager",
            "location": {"name": "Zürich"},
            "absolute_url": "https://boards.greenhouse.io/acme/jobs/123",
            "content": "<p>Manage operations</p>",
            "updated_at": "2026-01-01T10:00:00Z",
        }]}
    monkeypatch.setattr(ats_sources, "_fetch_json", fake_fetch)
    response = client.post("/api/research/ats/import", json={
        "company_name": "Acme AG",
        "career_url": "https://boards.greenhouse.io/acme",
    })
    assert response.status_code == 200
    assert response.json()["jobs_imported"] == 1
    jobs = client.get("/api/jobs")
    assert jobs.status_code == 200
    assert jobs.json()[0]["title"] == "Operations Manager"


def test_restricted_source_is_logged_without_bypass(monkeypatch):
    monkeypatch.setattr(ats_sources, "_fetch_json", lambda url: (403, None))
    response = client.post("/api/research/ats/import", json={
        "company_name": "Locked AG",
        "career_url": "https://jobs.ashbyhq.com/locked",
    })
    assert response.status_code == 200
    assert response.json()["status"] == "Zugriff eingeschränkt"
    assert response.json()["jobs_imported"] == 0
    logs = client.get("/api/research/logs")
    assert any(item["status"] == "Zugriff eingeschränkt" for item in logs.json())
