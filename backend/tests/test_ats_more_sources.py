import xml.etree.ElementTree as ET

import httpx
import pytest

from app.services import ats_sources


@pytest.mark.parametrize("url,expected", [
    ("https://apply.workable.com/acme/", ("workable", "acme")),
    ("https://careers.smartrecruiters.com/Acme1", ("smartrecruiters", "Acme1")),
    ("https://acme.recruitee.com", ("recruitee", "acme")),
    ("https://acme.jobs.personio.de/?language=de", ("personio", "acme.jobs.personio.de")),
    ("https://acme.teamtailor.com/jobs", ("teamtailor", "acme")),
])
def test_company_boards_are_recognised(url, expected):
    assert ats_sources.identify_source(url) == expected


@pytest.mark.parametrize("url", [
    "http://acme.recruitee.com", "https://recruitee.com", "https://evil.com/acme.recruitee.com",
    "https://acme.recruitee.com.evil.com", "https://a.b.recruitee.com", "https://apply.workable.com/..",
    "https://apply.workable.com/a?x", "https://apply.workable.com/%2e%2e%2fadmin",
])
def test_lookalike_or_unsafe_addresses(url):
    if url.endswith("a?x"):
        assert ats_sources.identify_source(url) == ("workable", "a")
        return
    with pytest.raises(ValueError):
        ats_sources.identify_source(url)


def test_personio_feed(monkeypatch):
    feed = ET.fromstring("<w><position><id>7</id><office>Zürich</office><name>Projektleitung</name><schedule>part-time</schedule><createdAt>2026-12-03T10:48:46+00:00</createdAt><jobDescriptions><jobDescription><name>Aufgaben</name><value>&lt;p&gt;Leiten&lt;/p&gt;</value></jobDescription></jobDescriptions></position></w>")
    monkeypatch.setattr(ats_sources, "_fetch_xml", lambda url: (200, feed))
    source, jobs, status = ats_sources.fetch_public_jobs("https://acme.jobs.personio.de")
    assert (source, status, len(jobs)) == ("personio", 200, 1)
    assert jobs[0]["url"] == "https://acme.jobs.personio.de/job/7"
    assert jobs[0]["description"] == "Aufgaben Leiten"


def test_smartrecruiters_reads_all_pages(monkeypatch):
    def fake(url):
        offset = int(url.rsplit("=", 1)[1])
        return 200, {"totalFound": 150, "content": [{"id": str(offset + i), "name": "Stelle"} for i in range(100 if offset == 0 else 50)]}
    monkeypatch.setattr(ats_sources, "_fetch_json", fake)
    assert len(ats_sources.fetch_public_jobs("https://jobs.smartrecruiters.com/Acme")[1]) == 150


def test_unsafe_job_links_are_dropped(monkeypatch):
    monkeypatch.setattr(ats_sources, "_fetch_json", lambda url: (200, {"offers": [
        {"title": "A", "careers_url": "javascript:alert(1)"}, {"title": "B", "careers_url": "https://acme.recruitee.com/o/b", "published_at": "2026-12-15 10:26:39 UTC"}]}))
    jobs = ats_sources.fetch_public_jobs("https://acme.recruitee.com")[1]
    assert [job["title"] for job in jobs] == ["B"]
    assert jobs[0]["published_at"] == "2026-12-15 10:26:39+00:00"


@pytest.mark.parametrize("source_url", ["https://acme.recruitee.com", "https://apply.workable.com/acme", "https://jobs.smartrecruiters.com/acme"])
def test_blocked_feed_keeps_status(monkeypatch, source_url):
    monkeypatch.setattr(ats_sources, "_fetch_json", lambda url: (403, None))
    assert ats_sources.fetch_public_jobs(source_url)[1:] == ([], 403)


@pytest.mark.parametrize("body", [
    b'<!DOCTYPE x [<!ENTITY a "b">]><x>&a;</x>', b"<x>", '<!DOCTYPE x><x/>'.encode("utf-16"),
])
def test_dangerous_or_broken_xml_is_rejected(monkeypatch, body):
    real = httpx.Client
    monkeypatch.setattr(ats_sources.httpx, "Client", lambda **kw: real(transport=httpx.MockTransport(lambda request: httpx.Response(200, content=body)), **kw))
    with pytest.raises(ValueError):
        ats_sources._fetch_xml("https://acme.teamtailor.com/jobs.rss")


def test_oversized_feed_is_rejected(monkeypatch):
    real = httpx.Client
    monkeypatch.setattr(ats_sources, "MAX_FEED_BYTES", 10)
    monkeypatch.setattr(ats_sources.httpx, "Client", lambda **kw: real(transport=httpx.MockTransport(lambda request: httpx.Response(200, content=b"x" * 50)), **kw))
    with pytest.raises(ValueError):
        ats_sources._fetch_json("https://acme.recruitee.com/api/offers/")
