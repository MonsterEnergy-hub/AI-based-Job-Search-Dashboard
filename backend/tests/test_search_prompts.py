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


def test_generate_platform_prompts_and_keep_versions():
    profile = client.put("/api/profile", json={
        "professional_summary": "Erfahrene Projektleiterin im Gesundheitswesen",
        "skills": ["Projektmanagement", "Stakeholder Management"],
        "interests": ["Teamführung"],
        "values": ["Sinnvolle Arbeit"],
        "ikigai": {"enjoy": ["Menschen entwickeln"], "strengths": ["Moderation"]},
        "likert_assessments": [{"criterion": "Autonomie", "score": 5, "scale": 5}],
        "preferences": {
            "location": "Zürich",
            "target_roles": ["Projektleiterin", "Operations Managerin"],
            "employment_percent": "80–100 %",
            "work_model": "Hybrid",
        },
    })
    assert profile.status_code == 200
    approved = client.post("/api/master-knowledge/profile/review", json={"confirmed_by_user": True})
    assert approved.status_code == 200

    generated = client.post("/api/search-prompts/generate", json={
        "platforms": ["jobs_ch", "company_sites"]
    })
    assert generated.status_code == 200
    assert len(generated.json()) == 2
    assert "Zürich" in generated.json()[0]["prompt_text"]
    assert "80–100 %" in generated.json()[0]["prompt_text"]
    assert "Menschen entwickeln" in generated.json()[0]["prompt_text"]
    assert "Autonomie" in generated.json()[0]["prompt_text"]
    assert "KI-Passung von 1 bis 10" in generated.json()[0]["prompt_text"]

    again = client.post("/api/search-prompts/generate", json={
        "platforms": ["jobs_ch"]
    })
    assert again.status_code == 200
    assert again.json()[0]["version"] == 2

    history = client.get("/api/search-prompts")
    assert history.status_code == 200
    assert len(history.json()) == 3

def test_search_prompts_use_approved_master_knowledge_and_hidden_rules():
    evidence = client.post("/api/master-knowledge/items", json={
        "title": "Arbeitszeugnis – Projektleitung",
        "source_type": "employment_reference",
        "content": "Steuerte ein bereichsübergreifendes Projekt bei Acme AG und reduzierte die Durchlaufzeit um 18 Prozent. Privat: Geheimphrase Nina Zuhause.",
        "private_values": {"private": ["Geheimphrase Nina Zuhause"]},
    })
    assert evidence.status_code == 201
    approved = client.post("/api/master-knowledge/items/" + evidence.json()["id"] + "/review", json={"confirmed_by_user": True})
    assert approved.status_code == 200

    state = client.get("/api/master-knowledge").json()
    member = state["committee"][0]
    member["instructions"] = "Prüfe Führungserfahrung anhand des Arbeitszeugnisses."
    assert client.put("/api/master-knowledge/committee/" + member["role_key"], json=member).status_code == 200
    rule = next(item for item in state["rules"] if item["rule_key"] == "master_knowledge")
    rule["instructions"] = "Jede Suche muss konkrete Belege aus freigegebenen Arbeitszeugnissen nutzen."
    assert client.put("/api/master-knowledge/rules/" + rule["rule_key"], json=rule).status_code == 200

    generated = client.post("/api/search-prompts/generate", json={"platforms": ["jobs_ch"]})
    assert generated.status_code == 200
    prompt = generated.json()[0]["prompt_text"]
    assert "reduzierte die Durchlaufzeit um 18 Prozent" in prompt
    assert "Prüfe Führungserfahrung anhand des Arbeitszeugnisses." in prompt
    assert "konkrete Belege aus freigegebenen Arbeitszeugnissen nutzen" in prompt
    assert "Geheimphrase Nina Zuhause" not in prompt
