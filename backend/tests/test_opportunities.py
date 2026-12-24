from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.main import app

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


def test_company_and_job_import_with_duplicate_guard():
    company = client.post("/api/companies", json={"name": "Beispiel AG"})
    assert company.status_code == 201
    duplicate_company = client.post("/api/companies", json={"name": "BEISPIEL AG"})
    assert duplicate_company.status_code == 200
    assert duplicate_company.json()["id"] == company.json()["id"]

    payload = {
        "company_name": "Beispiel AG",
        "title": "Projektleiterin",
        "original_url": "https://example.com/jobs/123",
        "location": "Zürich",
        "employment_percent": "80–100 %",
        "requirements": ["Projektmanagement"],
    }
    created = client.post("/api/jobs/import", json=payload)
    assert created.status_code == 201
    assert created.json()["company"]["name"] == "Beispiel AG"

    duplicate = client.post("/api/jobs/import", json=payload)
    assert duplicate.status_code == 409


def test_job_rating_ranges_and_sorting_are_independent():
    client.post("/api/companies", json={"name": "Rating AG"})
    base = {"company_name": "Rating AG", "title": "Role", "original_url": "https://example.com/rating-role"}
    one = client.post("/api/jobs/import", json=base).json()
    base2 = {**base, "title": "Role Two", "original_url": "https://example.com/rating-role-two"}
    two = client.post("/api/jobs/import", json=base2).json()
    assert client.patch(f"/api/jobs/{one['id']}/ratings", json={"ai_fit_score": 8, "user_rating": 4}).status_code == 200
    assert client.patch(f"/api/jobs/{two['id']}/ratings", json={"ai_fit_score": 5, "user_rating": 2}).status_code == 200
    ai = client.get("/api/jobs", params={"min_ai_score": 7, "max_ai_score": 10}).json()
    assert [item["id"] for item in ai] == [one["id"]]
    personal = client.get("/api/jobs", params={"min_user_rating": 1, "max_user_rating": 2}).json()
    assert [item["id"] for item in personal] == [two["id"]]
    both = client.get("/api/jobs", params={"min_ai_score": 7, "max_ai_score": 10, "min_user_rating": 4, "max_user_rating": 5}).json()
    assert [item["id"] for item in both] == [one["id"]]
    sorted_jobs = client.get("/api/jobs", params={"sort_by": "user_rating"}).json()
    assert sorted_jobs[0]["user_rating"] == 4
    invalid = client.get("/api/jobs", params={"min_ai_score": 8, "max_ai_score": 4})
    assert invalid.status_code == 422
