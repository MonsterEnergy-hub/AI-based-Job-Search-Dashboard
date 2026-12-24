import asyncio
import json

import pytest

from app.services import ai_providers, job_evaluation


def test_gemini_connection_check_sends_key_in_header_not_url(monkeypatch):
    secret = "test-gemini-key-that-is-never-a-real-secret"
    captured = {}

    class Response:
        status_code = 200

    class Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def get(self, url, headers=None, **kwargs):
            captured.update(url=url, headers=headers or {}, kwargs=kwargs)
            return Response()

    monkeypatch.setattr(ai_providers, "get_api_key", lambda provider: secret)
    monkeypatch.setattr(ai_providers.httpx, "AsyncClient", lambda **kwargs: Client())

    result = asyncio.run(ai_providers.test_provider("gemini"))

    assert result["success"] is True
    assert captured["url"] == ai_providers.PROVIDERS["gemini"]["url"]
    assert secret not in captured["url"]
    assert captured["headers"]["x-goog-api-key"] == secret
    assert secret not in json.dumps(captured["kwargs"])


@pytest.mark.parametrize("provider", ["openai", "anthropic", "gemini"])
def test_provider_request_keeps_secret_out_of_url_and_body(provider):
    secret = "test-provider-key-never-a-real-secret"
    payload = {"job": {"title": "Project Lead"}, "profile": {"skills": ["Planning"]}}

    url, headers, body = job_evaluation._provider_request(provider, "test-model-1", secret, payload)

    assert secret not in url
    assert secret not in json.dumps(body)
    assert secret in str(headers.values())
    assert "Project Lead" in json.dumps(body)


def test_openai_evaluation_accepts_only_evidence_present_in_payload(monkeypatch):
    secret = "test-openai-key-never-a-real-secret"
    payload = {"job": {"description": "Lead cross-functional projects."}}
    captured = {}

    response_body = {
        "choices": [{
            "message": {
                "content": json.dumps({
                    "score": 8,
                    "company_fit_score": 4,
                    "job_fit_score": 5,
                    "ikigai_fit_score": 4,
                    "company_fit_rationale": "Unternehmenskontext belegt.",
                    "job_fit_rationale": "Aufgaben passen gut.",
                    "ikigai_fit_rationale": "Interessen passen.",
                    "search_criterion_scores": {"ikigai": 4, "skills": 5, "culture": 4, "salary": 3, "location": 3, "work_model": 4, "industry": 4, "growth": 4},
                    "rationale": "Starke belegte Passung.",
                    "strengths": ["Projektleitung"],
                    "gaps": [],
                    "risks": [],
                    "evidence": ["Lead cross-functional projects."],
                    "unknowns": [],
                    "recommendation": "Bewerbung prüfen.",
                    "confidence": "medium",
                })
            }
        }]
    }

    async def fake_post(url, headers, body):
        captured.update(url=url, headers=headers, body=body)
        return response_body

    monkeypatch.setattr(job_evaluation, "get_api_key", lambda provider: secret)
    monkeypatch.setattr(job_evaluation, "_bounded_post", fake_post)

    result = asyncio.run(job_evaluation.evaluate_with_provider("openai", "test-model-1", payload))

    assert result["score"] == 8
    assert result["company_fit_score"] == 4
    assert result["search_criterion_scores"]["ikigai"] == 4
    assert secret in captured["headers"]["Authorization"]
    assert secret not in captured["url"]
    assert secret not in json.dumps(captured["body"])
    assert payload["job"]["description"] in json.dumps(captured["body"])


def test_evaluation_rejects_unverifiable_ai_evidence(monkeypatch):
    payload = {"job": {"description": "Stakeholder management."}}
    response_body = {
        "choices": [{
            "message": {
                "content": json.dumps({
                    "score": 7,
                    "company_fit_score": 4,
                    "job_fit_score": 5,
                    "ikigai_fit_score": 4,
                    "company_fit_rationale": "Unternehmenskontext belegt.",
                    "job_fit_rationale": "Aufgaben passen gut.",
                    "ikigai_fit_rationale": "Interessen passen.",
                    "search_criterion_scores": {"ikigai": 4, "skills": 5, "culture": 4, "salary": 3, "location": 3, "work_model": 4, "industry": 4, "growth": 4},
                    "rationale": "Gute Passung.",
                    "strengths": [],
                    "gaps": [],
                    "risks": [],
                    "evidence": ["Invented qualification."],
                    "unknowns": [],
                    "recommendation": "Prüfen.",
                    "confidence": "low",
                })
            }
        }]
    }

    monkeypatch.setattr(job_evaluation, "get_api_key", lambda provider: "test-key")
    monkeypatch.setattr(job_evaluation, "_bounded_post", lambda *args: _async_value(response_body))

    with pytest.raises(RuntimeError, match="nicht belegbare Zitate"):
        asyncio.run(job_evaluation.evaluate_with_provider("openai", "test-model-1", payload))


async def _async_value(value):
    return value


@pytest.mark.parametrize(
    ("provider", "response_data", "expected"),
    [
        ("openai", {"data": [{"id": "gpt-4.1"}, {"id": "gpt-4.1-mini"}, {"id": "bad model"}]}, ["gpt-4.1", "gpt-4.1-mini"]),
        ("anthropic", {"data": [{"id": "claude-sonnet-4-5"}, {"id": "claude-opus-4-1"}]}, ["claude-opus-4-1", "claude-sonnet-4-5"]),
        ("gemini", {"models": [
            {"name": "models/gemini-2.5-pro", "supportedGenerationMethods": ["generateContent"]},
            {"name": "models/gemini-2.5-embed", "supportedGenerationMethods": ["embedContent"]},
        ]}, ["gemini-2.5-pro"]),
    ],
)
def test_list_provider_models_uses_provider_auth_and_returns_supported_models(monkeypatch, provider, response_data, expected):
    captured = {}

    class Response:
        status_code = 200
        content = json.dumps(response_data).encode()

        @staticmethod
        def json():
            return response_data

    class Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def get(self, url, headers=None, **kwargs):
            captured.update(url=url, headers=headers or {}, kwargs=kwargs)
            return Response()

    secret = "test-model-list-key-never-a-real-secret"
    monkeypatch.setattr(job_evaluation, "get_api_key", lambda selected: secret)
    monkeypatch.setattr(job_evaluation.httpx, "AsyncClient", lambda **kwargs: Client())

    result = asyncio.run(job_evaluation.list_provider_models(provider))

    assert result == expected
    assert captured["url"] == job_evaluation.PROVIDERS[provider]["url"]
    assert "params" not in captured["kwargs"]
    assert secret not in captured["url"]
    if provider == "openai":
        assert captured["headers"]["Authorization"] == f"Bearer {secret}"
    elif provider == "anthropic":
        assert captured["headers"]["x-api-key"] == secret
    else:
        assert captured["headers"]["x-goog-api-key"] == secret
