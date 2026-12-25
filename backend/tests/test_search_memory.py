import json

from app.services import search_memory
from test_claude_code import SUBSCRIPTION, clean, client, fake_cli, override_get_db, profile  # noqa: F401

HIT = {"title": "Projektleiterin", "company": "A AG", "location": "Zürich", "score": 3, "url": "https://a.ch/1"}
FEED = [{"title": "Projektleiterin Bildung (w/m/d)", "url": "https://jobs.lever.co/b/1", "location": "Zürich"},
        {"title": "Koch", "url": "https://jobs.lever.co/b/2", "location": "Zürich"},
        {"title": "Projektleiterin", "url": "https://jobs.lever.co/b/3", "location": "Genf"}]


def test_hidden_hits_employers_and_direct_jobs(monkeypatch):
    profile()
    client.put("/api/assistant/search-range", json={"score_min": 7, "score_max": 10, "rating_min": 4, "rating_max": 5})
    monkeypatch.setattr(search_memory, "fetch_public_jobs", lambda url: ("lever", FEED, 200))
    calls = []
    answer = {"jobs": [HIT], "rankings": ["Ranking 2026"], "employers": [{"name": "B AG", "career_url": "https://jobs.lever.co/b"}]}
    fake_cli(monkeypatch, SUBSCRIPTION, calls=calls, answer=json.dumps(answer))
    digest = client.get("/api/assistant/context").json()["digest"]

    def search():
        return client.post("/api/assistant/job-search", json={"query": "Bildung", "context_digest": digest}).json()

    first = search()
    assert len(first["hidden_ids"]) == 1 and first["new"] == 1 and "noch ohne Score" in first["summary"]
    titles = {job["title"] for job in client.get("/api/jobs").json()}
    assert titles == {"Projektleiterin", "Projektleiterin Bildung (w/m/d)"}
    assert search_memory.FOCI[0] in calls[-1][1]["input"]
    second = search()
    assert (second["new"], second["hidden_ids"]) == (0, [])
    assert search_memory.FOCI[1] in calls[-1][1]["input"] and "Ranking 2026" in calls[-1][1]["input"] and "B AG" in calls[-1][1]["input"]
    assert client.get("/api/assistant/context").json()["digest"] == digest
