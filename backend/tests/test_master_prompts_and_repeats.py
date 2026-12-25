import json

import pytest
from sqlalchemy import select

from app.models.job import Job
from app.services.cv_optimization import _station_order
from app.services.cv_stations import reorder_stations
from test_claude_code import SUBSCRIPTION, TestingSession, clean, client, fake_cli, override_get_db, profile  # noqa: F401

HIT = {"title": "Projektleiterin (m/w/d)", "company": "Beispiel AG", "location": "Zürich", "url": "https://a.ch/1", "score": 8}


def search(monkeypatch, *hits):
    calls = []
    fake_cli(monkeypatch, SUBSCRIPTION, answer=json.dumps({"jobs": list(hits)}), calls=calls)
    digest = client.get("/api/assistant/context").json()["digest"]
    response = client.post("/api/assistant/job-search", json={"query": "Projektleitung", "context_digest": digest})
    assert response.status_code == 200, response.text
    return response.json(), calls[-1][1]["input"]


def test_same_ad_is_not_shown_twice_even_from_another_portal(monkeypatch):
    profile()
    assert search(monkeypatch, HIT)[0]["new"] == 1
    result, sent = search(monkeypatch, HIT, {**HIT, "title": "Projektleiterin", "url": "https://portal.ch/x", "location": "Zürich, Schweiz"})
    assert (result["new"], result["known"], result["job_ids"]) == (0, 1, [])
    assert "Projektleiterin (m/w/d) | Beispiel AG | Zürich" in sent


@pytest.mark.parametrize("change", [
    {"title": "Teamleiterin"}, {"company": "Andere AG"}, {"location": "Bern"}, {"location": None},
])
def test_similar_jobs_are_not_blocked(monkeypatch, change):
    profile()
    search(monkeypatch, HIT)
    assert search(monkeypatch, {**HIT, "url": "https://a.ch/2", **change})[0]["new"] == 1


def test_two_jobs_on_one_overview_page_are_both_kept(monkeypatch):
    profile()
    other = {**HIT, "title": "Kursleiterin"}
    assert search(monkeypatch, HIT, other)[0]["new"] == 2
    assert search(monkeypatch, HIT, other)[0]["new"] == 0
    db = TestingSession()
    assert len(set(db.scalars(select(Job.original_url)))) == 2
    db.close()


def test_saved_search_prompt_is_really_used(monkeypatch):
    profile()
    assert "Karriereseiten" in search(monkeypatch, HIT)[1]
    assert client.post("/api/search-prompts", json={"platform": "search", "prompt_text": "Nur Stellen bei Museen suchen, von Erika Muster."}).status_code == 201
    sent = search(monkeypatch, HIT)[1]
    assert "Nur Stellen bei Museen" in sent and "Erika" not in sent
    assert client.post("/api/search-prompts", json={"platform": "cv", "prompt_text": "x" * 6001}).status_code == 422


CV = "Profil\n\nBerufserfahrung\nLehrer, Schule A, 2020-2024\n- Unterricht\n\nProjektleiter, Firma B, 2015-2020\n- Budget\n- Team\n\nAusbildung\nBachelor"


def test_stations_move_as_whole_blocks_and_nothing_is_lost():
    result = reorder_stations(CV, ["Projektleiter, Firma B, 2015-2020", "Lehrer, Schule A, 2020-2024"])
    assert result == "Profil\n\nBerufserfahrung\nProjektleiter, Firma B, 2015-2020\n- Budget\n- Team\n\nLehrer, Schule A, 2020-2024\n- Unterricht\n\nAusbildung\nBachelor"
    assert sorted(result.splitlines()) == sorted(CV.splitlines())


@pytest.mark.parametrize("stations", [["Lehrer, Schule A, 2020-2024"], ["Lehrer", "Projektleiter, Firma B, 2015-2020"], ["Lehrer, Schule A, 2020-2024", "Bachelor"]])
def test_ambiguous_station_order_is_refused(stations):
    with pytest.raises(ValueError):
        reorder_stations(CV, stations)


def test_station_order_becomes_a_reviewable_suggestion():
    order = {"stations": ["Projektleiter, Firma B, 2015-2020", "Lehrer, Schule A, 2020-2024"], "end_before": "Ausbildung", "reason": "Relevanter"}
    suggestion = _station_order(order, {"content": CV})
    assert suggestion["kind"] == "station_order" and suggestion["proposed_text"].startswith("Projektleiter")
    assert _station_order({**order, "stations": list(reversed(order["stations"]))}, {"content": CV}) is None
    assert _station_order({**order, "stations": ["Erfunden", "Auch"]}, {"content": CV}) is None


def test_export_combines_order_and_text_changes():
    from types import SimpleNamespace
    from app.services.cv_export import compose_cv_text
    order = _station_order({"stations": ["Projektleiter, Firma B, 2015-2020", "Lehrer, Schule A, 2020-2024"], "end_before": "", "reason": ""}, {"content": CV})
    draft = SimpleNamespace(export_source_content=CV, suggestions=[order, {"original_text": "- Budget", "proposed_text": "- Budget verantwortet"}])
    text = compose_cv_text(SimpleNamespace(ai_safe_content=""), draft, [0, 1], restore_private_data=False)
    assert text.index("Projektleiter") < text.index("- Budget verantwortet") < text.index("Lehrer") < text.index("Ausbildung")
    draft.suggestions[0] = {**order, "proposed_text": "Projektleiter, Firma B, 2015-2020"}
    with pytest.raises(ValueError):
        compose_cv_text(SimpleNamespace(ai_safe_content=""), draft, [0], restore_private_data=False)
