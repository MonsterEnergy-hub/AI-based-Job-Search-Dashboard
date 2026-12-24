# Workable-, SmartRecruiters-, Recruitee-, Personio- und Teamtailor-Adapter: angepasst aus
# ats-job-feeds (Copyright (c) 2026 Datafjord) und ats-jobs-examples (Copyright (c) 2026 wiks-sq),
# beide MIT. Lizenztext und Änderungen: THIRD_PARTY_NOTICES.md
import html
import json
import re
import xml.etree.ElementTree as ET
from urllib.parse import urlparse

import httpx

SUPPORTED_HOSTS = {
    "boards.greenhouse.io": "greenhouse",
    "job-boards.greenhouse.io": "greenhouse",
    "jobs.lever.co": "lever",
    "jobs.ashbyhq.com": "ashby",
    "apply.workable.com": "workable",
    "careers.smartrecruiters.com": "smartrecruiters",
    "jobs.smartrecruiters.com": "smartrecruiters",
}
# Bei diesen Systemen steht die Firma als Subdomain in der Adresse.
SUBDOMAIN_HOSTS = {
    ".recruitee.com": "recruitee",
    ".jobs.personio.de": "personio",
    ".jobs.personio.com": "personio",
    ".teamtailor.com": "teamtailor",
}
BOARD_ID = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9_.-]{0,98}[A-Za-z0-9])?")
MAX_FEED_BYTES = 15_000_000
MAX_FEED_JOBS = 500
TIMEOUT = httpx.Timeout(12.0, connect=5.0)
USER_AGENT = "CareerOS/0.1 (local career research; contact: local-user)"


def _clean(value: str | None) -> str | None:
    if not value:
        return None
    value = re.sub(r"<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", html.unescape(value)).strip()


def identify_source(career_url: str) -> tuple[str, str]:
    parsed = urlparse(career_url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme == "https":
        for suffix, source in SUBDOMAIN_HOSTS.items():
            board = host.removesuffix(suffix)
            if board != host and re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", board) and board not in {"www", "app", "api"}:
                return source, host if source == "personio" else board
    if parsed.scheme != "https" or host not in SUPPORTED_HOSTS:
        raise ValueError("Diese URL gehört nicht zu einer unterstützten öffentlichen ATS-Karriereseite.")
    board = next((part for part in parsed.path.split("/") if part), "")
    if not BOARD_ID.fullmatch(board) or ".." in board:
        raise ValueError("Auf der Karriereseite konnte keine Board-Kennung erkannt werden.")
    return SUPPORTED_HOSTS[host], board


def _fetch_json(url: str) -> tuple[int, object]:
    with httpx.Client(timeout=TIMEOUT, follow_redirects=False, headers={"User-Agent": USER_AGENT, "Accept": "application/json"}) as client:
        status, content = _read_limited(client, url)
        return status, json.loads(content) if status == 200 else None


def _read_limited(client: httpx.Client, url: str) -> tuple[int, bytes]:
    with client.stream("GET", url) as response:
        chunks, size = [], 0
        for chunk in response.iter_bytes():
            size += len(chunk)
            if size > MAX_FEED_BYTES:
                raise ValueError("Der Stellen-Feed ist unerwartet gross und wurde nicht gelesen.")
            chunks.append(chunk)
        return response.status_code, b"".join(chunks)


def _fetch_xml(url: str) -> tuple[int, ET.Element | None]:
    with httpx.Client(timeout=TIMEOUT, follow_redirects=False, headers={"User-Agent": USER_AGENT, "Accept": "application/xml"}) as client:
        status, content = _read_limited(client, url)
    if status != 200:
        return status, None
    # Stellen-Feeds brauchen keine DTD; damit sind Entity-Angriffe ausgeschlossen.
    # Nur UTF-8, sonst liesse sich die Prüfung mit einer anderen Kodierung umgehen.
    text = content.decode("utf-8-sig")
    if "<!DOCTYPE" in text or "<!ENTITY" in text:
        raise ValueError("Der Stellen-Feed enthält unerlaubte XML-Definitionen.")
    try:
        return status, ET.fromstring(re.sub(r"^\s*<\?xml[^>]*\?>", "", text))
    except ET.ParseError:
        raise ValueError("Der Stellen-Feed ist kein gültiges XML.") from None


def _job(title, url, *, location=None, description=None, published_at=None, work_model=None, employment=None) -> dict:
    return {"title": title, "url": url, "location": location or None, "description": _clean(description),
            "published_at": published_at, "work_model": work_model, "employment_percent": employment}


def _workable(board: str) -> tuple[int, list[dict]]:
    status, data = _fetch_json(f"https://apply.workable.com/api/v1/widget/accounts/{board}?details=true")
    return status, [_job(
        item.get("title"), item.get("url"), description=item.get("description"),
        location=", ".join(part for part in (item.get("city"), item.get("country")) if part),
        published_at=item.get("published_on") or item.get("created_at"),
        work_model="Remote" if item.get("telecommuting") else None, employment=item.get("employment_type"),
    ) for item in (data or {}).get("jobs", [])]


def _smartrecruiters(board: str) -> tuple[int, list[dict]]:
    jobs: list[dict] = []
    while len(jobs) < MAX_FEED_JOBS:
        status, data = _fetch_json(f"https://api.smartrecruiters.com/v1/companies/{board}/postings?limit=100&offset={len(jobs)}")
        if status != 200:
            return status, []
        page = (data or {}).get("content") or []
        for item in page:
            place = item.get("location") or {}
            jobs.append(_job(
                item.get("name"), f"https://jobs.smartrecruiters.com/{board}/{item.get('id')}",
                location=place.get("fullLocation") or ", ".join(part for part in (place.get("city"), place.get("country")) if part),
                published_at=item.get("releasedDate"), work_model="Remote" if place.get("remote") else None,
                employment=(item.get("typeOfEmployment") or {}).get("label"),
            ))
        if not page or len(jobs) >= (data.get("totalFound") or 0):
            break
    return 200, jobs


def _recruitee(board: str) -> tuple[int, list[dict]]:
    status, data = _fetch_json(f"https://{board}.recruitee.com/api/offers/")
    return status, [_job(
        item.get("title"), item.get("careers_url"), location=item.get("location"),
        description=(item.get("description") or "") + " " + (item.get("requirements") or ""),
        published_at=str(item.get("published_at") or "").replace(" UTC", "+00:00") or None, work_model="Remote" if item.get("remote") else None,
    ) for item in (data or {}).get("offers", [])]


def _personio(host: str) -> tuple[int, list[dict]]:
    status, root = _fetch_xml(f"https://{host}/xml")
    return status, [_job(
        item.findtext("name"), f"https://{host}/job/{item.findtext('id')}", location=item.findtext("office"),
        description=" ".join((part.findtext("name") or "") + " " + (part.findtext("value") or "")
                             for part in item.findall("jobDescriptions/jobDescription")),
        published_at=item.findtext("createdAt"), employment=item.findtext("schedule"),
    ) for item in (root.iter("position") if root is not None else [])]


def _teamtailor(board: str) -> tuple[int, list[dict]]:
    status, root = _fetch_xml(f"https://{board}.teamtailor.com/jobs.rss")
    names = {"tt": "https://teamtailor.com/locations"}
    return status, [_job(
        item.findtext("title"), item.findtext("link"), description=item.findtext("description"),
        location=", ".join(filter(None, (place.findtext("tt:city", namespaces=names) for place in item.findall(".//tt:location", names)))),
    ) for item in (root.iter("item") if root is not None else [])]


MORE_SOURCES = {"workable": _workable, "smartrecruiters": _smartrecruiters, "recruitee": _recruitee,
                "personio": _personio, "teamtailor": _teamtailor}


def fetch_public_jobs(career_url: str) -> tuple[str, list[dict], int]:
    source, board = identify_source(career_url)
    if source in MORE_SOURCES:
        status, jobs = MORE_SOURCES[source](board)
        # Links müssen auf eine https-Seite zeigen, da sie im Dashboard anklickbar sind.
        return source, [job for job in jobs[:MAX_FEED_JOBS] if job["title"] and str(job["url"] or "").startswith("https://")], status
    if source == "greenhouse":
        url = f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true"
        status, payload = _fetch_json(url)
        if status == 200:
            jobs = [{
                "title": item.get("title"),
                "location": (item.get("location") or {}).get("name"),
                "url": item.get("absolute_url"),
                "description": _clean(item.get("content")),
                "published_at": item.get("updated_at"),
                "work_model": None,
                "employment_percent": None,
            } for item in payload.get("jobs", [])]
        else:
            jobs = []
    elif source == "lever":
        url = f"https://api.lever.co/v0/postings/{board}?mode=json"
        status, payload = _fetch_json(url)
        if status == 200:
            jobs = [{
                "title": item.get("text"),
                "location": (item.get("categories") or {}).get("location"),
                "url": item.get("hostedUrl") or item.get("applyUrl"),
                "description": _clean(item.get("descriptionPlain") or item.get("description")),
                "published_at": None,
                "work_model": None,
                "employment_percent": (item.get("categories") or {}).get("commitment"),
            } for item in payload]
        else:
            jobs = []
    else:
        url = f"https://api.ashbyhq.com/posting-api/job-board/{board}"
        status, payload = _fetch_json(url)
        if status == 200:
            jobs = [{
                "title": item.get("title"),
                "location": item.get("location"),
                "url": item.get("jobUrl"),
                "description": _clean(item.get("descriptionPlain") or item.get("descriptionHtml")),
                "published_at": item.get("publishedAt"),
                "work_model": item.get("workplaceType"),
                "employment_percent": item.get("employmentType"),
            } for item in payload.get("jobs", [])]
        else:
            jobs = []
    return source, [job for job in jobs if job.get("title") and job.get("url")], status
