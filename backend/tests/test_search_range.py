import json

from test_claude_code import SUBSCRIPTION, clean, client, fake_cli, override_get_db, profile  # noqa: F401

LOW = {"title": "Kursleiterin", "company": "A AG", "location": "Bern", "score": 4, "url": "https://a.ch/1"}
HIGH = {"title": "Programmleiterin", "company": "B AG", "location": "Bern", "score": 9, "url": "https://a.ch/2"}
RANGE = {"score_min": 7, "score_max": 10, "rating_min": 4, "rating_max": 5}


def test_range_is_saved_and_checked():
    assert client.put("/api/assistant/search-range", json=RANGE).status_code == 409
    profile()
    assert client.put("/api/assistant/search-range", json={**RANGE, "score_min": 11}).status_code == 422
    assert client.put("/api/assistant/search-range", json={**RANGE, "rating_min": 5, "rating_max": 2}).status_code == 422
    assert client.put("/api/assistant/search-range", json=RANGE).status_code == 200
    assert client.get("/api/assistant/search-range").json() == RANGE


def test_search_keeps_to_the_range_and_adds_related_terms(monkeypatch):
    profile()
    digest = client.get("/api/assistant/context").json()["digest"]
    client.put("/api/assistant/search-range", json=RANGE)
    calls = []
    fake_cli(monkeypatch, SUBSCRIPTION, calls=calls, answer=json.dumps({"jobs": [LOW, HIGH], "related_terms": ["Bildungsmanagerin"]}))
    result = client.post("/api/assistant/job-search", json={"query": "Bildung", "context_digest": digest}).json()
    assert result["new"] == 1 and "1 ausserhalb" in result["summary"]
    assert "7 bis 10 von 10" in calls[-1][1]["input"]
    assert "Bildungsmanagerin" in client.get("/api/ikigai/search-terms").json()["terms"]
    assert client.get("/api/assistant/context").json()["digest"] == digest
