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
        "company_name": "Beispiel AG",
        "title": "Senior Projektleitung",
        "original_url": "https://example.com/jobs/senior-project-lead",
        "description": "Leitung bereichsübergreifender Projekte.",
    })
    assert response.status_code == 201
    return response.json()


def test_application_creation_and_duplicate_protection():
    job = create_job()
    created = client.post("/api/applications", json={
        "job_id": job["id"],
        "status": "Speichern",
        "notes": "Rolle und Team genauer prüfen.",
    })
    assert created.status_code == 201
    body = created.json()
    assert body["status"] == "Speichern"
    assert body["job"]["title"] == "Senior Projektleitung"
    assert body["job"]["company"]["name"] == "Beispiel AG"

    duplicate = client.post("/api/applications", json={"job_id": job["id"]})
    assert duplicate.status_code == 409

    listed = client.get("/api/applications")
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()] == [body["id"]]


def test_manual_status_transition_is_recorded_and_applied_date_is_set():
    job = create_job()
    application = client.post("/api/applications", json={"job_id": job["id"]}).json()

    running = client.patch(f"/api/applications/{application['id']}", json={
        "status": "Im Rennen",
        "event_note": "Bewerbung wurde tatsächlich eingereicht.",
    })
    assert running.status_code == 200
    assert running.json()["status"] == "Im Rennen"
    assert running.json()["applied_at"] is not None
    assert running.json()["follow_up_anchor_at"] is not None

    events = client.get(f"/api/applications/{application['id']}/events")
    assert events.status_code == 200
    history = events.json()
    assert [event["to_status"] for event in history] == ["Speichern", "Im Rennen"]
    assert history[1]["from_status"] == "Speichern"
    assert history[1]["note"] == "Bewerbung wurde tatsächlich eingereicht."


def test_local_notes_contacts_and_follow_up_are_persisted():
    job = create_job()
    application = client.post("/api/applications", json={"job_id": job["id"]}).json()
    updated = client.patch(f"/api/applications/{application['id']}", json={
        "contact_name": "Test Kontakt",
        "contact_role": "Recruiting",
        "contact_email": "kontakt@example.test",
        "follow_up_at": "2027-01-05T09:00:00+01:00",
        "notes": "Nach dem Gespräch freundlich nachfragen.",
    })
    assert updated.status_code == 200
    body = updated.json()
    assert body["contact_name"] == "Test Kontakt"
    assert body["contact_email"] == "kontakt@example.test"
    assert body["follow_up_at"].startswith("2027-01-05T09:00:00")
    assert body["notes"] == "Nach dem Gespräch freundlich nachfragen."


def test_application_filters_and_validation():
    first_job = create_job()
    second_job = client.post("/api/jobs/import", json={
        "company_name": "Andere AG",
        "title": "Business Analyst",
        "original_url": "https://example.com/jobs/business-analyst",
    }).json()
    first = client.post("/api/applications", json={"job_id": first_job["id"], "status": "Speichern"}).json()
    second = client.post("/api/applications", json={"job_id": second_job["id"], "status": "Im Rennen"}).json()

    assert [item["id"] for item in client.get("/api/applications", params={"status": "Im Rennen"}).json()] == [second["id"]]
    assert [item["id"] for item in client.get("/api/applications", params={"q": "Business"}).json()] == [second["id"]]
    assert [item["id"] for item in client.get("/api/applications", params={"job_id": first_job["id"]}).json()] == [first["id"]]
    assert client.patch(f"/api/applications/{first['id']}", json={"status": "Unbekannt"}).status_code == 422
    assert client.patch(f"/api/applications/{first['id']}", json={"status": None}).status_code == 422
    assert client.get("/api/applications/not-found/events").status_code == 404


def test_missing_job_cannot_create_application():
    response = client.post("/api/applications", json={"job_id": "00000000-0000-0000-0000-000000000000"})
    assert response.status_code == 404


def test_follow_up_completion_returns_to_running_and_uses_only_manual_next_date():
    job = create_job()
    application = client.post("/api/applications", json={"job_id": job["id"], "status": "Zu kontaktieren"}).json()

    completed = client.post(f"/api/applications/{application['id']}/follow-up/complete", json={
        "note": "Recruiting telefonisch erreicht.",
        "next_follow_up_at": "2027-01-12T11:00:00+01:00",
    })
    assert completed.status_code == 200
    body = completed.json()
    assert body["status"] == "Im Rennen"
    assert body["last_follow_up_at"] is not None
    assert body["follow_up_at"].startswith("2027-01-12T11:00:00")
    assert body["follow_up_anchor_at"].startswith("2027-01-12T11:00:00")

    events = client.get(f"/api/applications/{application['id']}/events").json()
    assert events[-1]["to_status"] == "Im Rennen"
    assert events[-1]["note"] == "Recruiting telefonisch erreicht."


def test_follow_up_completion_without_date_does_not_schedule_another_reminder():
    job = create_job()
    application = client.post("/api/applications", json={"job_id": job["id"], "status": "Zu kontaktieren"}).json()
    completed = client.post(f"/api/applications/{application['id']}/follow-up/complete", json={"note": "Keine Antwort."})
    assert completed.status_code == 200
    assert completed.json()["status"] == "Im Rennen"
    assert completed.json()["follow_up_at"] is None
    assert completed.json()["follow_up_anchor_at"] is None
