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


def setup_function():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = override_get_db


def teardown_function():
    app.dependency_overrides.pop(get_db, None)


def test_conversation_is_persisted_and_can_be_reopened_and_deleted():
    created = client.post("/api/assistant/conversations")
    assert created.status_code == 201
    conversation_id = created.json()["id"]

    listed = client.get("/api/assistant/conversations")
    assert listed.status_code == 200
    assert listed.json()[0]["id"] == conversation_id

    detail = client.get(f"/api/assistant/conversations/{conversation_id}")
    assert detail.status_code == 200
    assert detail.json()["messages"] == []

    deleted = client.delete(f"/api/assistant/conversations/{conversation_id}")
    assert deleted.status_code == 204
    missing = client.get(f"/api/assistant/conversations/{conversation_id}")
    assert missing.status_code == 404

def test_provider_receives_only_last_ten_messages(monkeypatch):
    from app.models.assistant_conversation import AssistantConversation

    created = client.post("/api/assistant/conversations")
    conversation_id = created.json()["id"]
    db = TestingSession()
    conversation = db.get(AssistantConversation, conversation_id)
    conversation.title = "Historie"
    conversation.messages = [
        {"role": "user" if i % 2 == 0 else "assistant", "content": f"old-{i}"}
        for i in range(12)
    ]
    db.commit()
    db.close()

    captured = {}

    async def fake_post(url, headers, body):
        captured["body"] = body
        return object()

    monkeypatch.setattr("app.api.routes.assistant.get_api_key", lambda provider: "test-key")
    monkeypatch.setattr("app.api.routes.assistant.bounded_post", fake_post)
    monkeypatch.setattr("app.api.routes.assistant.response_text", lambda provider, response: "Antwort")
    monkeypatch.setattr("app.api.routes.assistant.normalize_usage", lambda *args: {})
    monkeypatch.setattr("app.api.routes.assistant.record_usage", lambda *args: None)

    response = client.post("/api/assistant/chat", json={
        "provider": "openai",
        "model": "gpt-test-model",
        "conversation_id": conversation_id,
        "messages": [{"role": "user", "content": "neue-frage"}],
    })
    assert response.status_code == 200
    prompt = captured["body"]["messages"][1]["content"]
    assert "old-0" not in prompt
    assert "old-11" in prompt
    assert "neue-frage" in prompt

    db = TestingSession()
    saved = db.get(AssistantConversation, conversation_id)
    assert saved.summary
    assert "old-0" in saved.summary
    db.close()

    exported = client.get(f"/api/assistant/conversations/{conversation_id}/export.md")
    assert exported.status_code == 200
    assert exported.headers["content-type"].startswith("text/markdown")
    assert "# Historie" in exported.text
    assert "old-0" in exported.text
