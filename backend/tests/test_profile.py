from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.main import app

test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)
Base.metadata.create_all(bind=test_engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


def test_profile_can_be_created_and_versioned():
    response = client.put("/api/profile", json={
        "full_name": "Testperson",
        "professional_summary": "Erfahrene Projektmanagerin",
        "skills": ["Projektmanagement", "Kommunikation"],
        "change_note": "Erstes Profil"
    })
    assert response.status_code == 200
    assert response.json()["version"] == 1
    assert response.json()["full_name"] == "Testperson"

    updated = client.put("/api/profile", json={
        "full_name": "Testperson",
        "professional_summary": "Erfahrene Projektmanagerin",
        "skills": ["Projektmanagement", "Kommunikation", "Moderation"],
        "change_note": "Kompetenzen ergänzt"
    })
    assert updated.status_code == 200
    assert updated.json()["version"] == 2

    versions = client.get("/api/profile/versions")
    assert versions.status_code == 200
    assert [v["version"] for v in versions.json()] == [2, 1]
