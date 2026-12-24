from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint_returns_ok() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "career-management-api",
    }


def test_api_rejects_untrusted_browser_origin() -> None:
    response = client.get(
        "/api/health",
        headers={"origin": "https://attacker.example"},
    )
    assert response.status_code == 403


def test_api_rejects_cross_site_fetch() -> None:
    response = client.get(
        "/api/health",
        headers={"sec-fetch-site": "cross-site"},
    )
    assert response.status_code == 403


def test_api_accepts_local_frontend_origin() -> None:
    response = client.get(
        "/api/health",
        headers={"origin": "http://127.0.0.1:3000"},
    )
    assert response.status_code == 200
