from fastapi.testclient import TestClient

from app.main import app
from app.api.routes import providers as provider_routes

client = TestClient(app)


def test_provider_list_never_exposes_secrets(monkeypatch):
    monkeypatch.setattr(provider_routes, "provider_status", lambda: [
        {"id": "openai", "name": "OpenAI", "connected": True, "storage": "macOS-Schlüsselbund"}
    ])
    response = client.get("/api/providers")
    assert response.status_code == 200
    assert "api_key" not in response.text
    assert "secret" not in response.text.lower()


def test_provider_key_validation():
    response = client.put("/api/providers/openai", json={"api_key": "short"})
    assert response.status_code == 422


def test_unknown_provider_rejected():
    response = client.post("/api/providers/not-a-provider/test")
    assert response.status_code == 422


def test_connect_provider_stores_key_without_echoing_it(monkeypatch):
    saved = {}
    secret = "test-only-provider-token-not-a-real-secret"

    def fake_save(provider, api_key):
        saved["provider"] = provider
        saved["api_key"] = api_key

    monkeypatch.setattr(provider_routes, "save_api_key", fake_save)
    response = client.put(
        "/api/providers/openai",
        json={"api_key": secret},
    )

    assert response.status_code == 200
    assert saved == {"provider": "openai", "api_key": secret}
    assert secret not in response.text


def test_keyring_failure_returns_safe_error_without_echoing_key(monkeypatch):
    secret = "test-only-provider-token-not-a-real-secret"

    def fail_save(provider, api_key):
        raise RuntimeError("secure keyring unavailable")

    monkeypatch.setattr(provider_routes, "save_api_key", fail_save)
    response = client.put(
        "/api/providers/openai",
        json={"api_key": secret},
    )

    assert response.status_code == 503
    assert "secure keyring unavailable" in response.json()["detail"]
    assert secret not in response.text


def test_disconnect_provider_removes_local_key(monkeypatch):
    deleted = []
    monkeypatch.setattr(
        provider_routes,
        "delete_api_key",
        lambda provider: deleted.append(provider),
    )

    response = client.delete("/api/providers/anthropic")

    assert response.status_code == 200
    assert deleted == ["anthropic"]
