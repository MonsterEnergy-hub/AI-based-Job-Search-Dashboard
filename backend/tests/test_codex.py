import asyncio
import json
import subprocess

import pytest

from app.services import codex
from test_claude_code import clean, client, override_get_db, profile  # noqa: F401

BUNDLED = {"models": [{"slug": "gpt-x-terra", "visibility": "list", "shell_type": "unified_exec"}]}


@pytest.fixture(autouse=True)
def home(monkeypatch, tmp_path):
    monkeypatch.setenv("CODEX_HOME", str(tmp_path))
    codex._status_cache = None
    yield tmp_path
    codex._status_cache = None


def fake_cli(monkeypatch, login="Logged in using ChatGPT", items=None, calls=None):
    def run(arguments, **kwargs):
        if arguments[1] == "login":
            return subprocess.CompletedProcess(arguments, 0, "", login)
        if arguments[1] == "debug":
            return subprocess.CompletedProcess(arguments, 0, json.dumps(BUNDLED), "")
        if arguments[1] == "features":
            return subprocess.CompletedProcess(arguments, 0, "shell_tool stable true\nplugins stable true\n", "")
        path = next(a.split("=", 1)[1] for a in arguments if a.startswith("model_catalog_json="))
        if calls is not None:
            calls.append((arguments, kwargs, json.loads(open(path, encoding="utf-8").read())))
        answer = {"type": "item.completed", "item": {"type": "agent_message", "text": "Hallo"}}
        events = [*(items or []), answer, {"type": "turn.completed", "usage": {"input_tokens": 10, "cached_input_tokens": 4, "output_tokens": 2}}]
        return subprocess.CompletedProcess(arguments, 0, "\n".join(map(json.dumps, events)), "")
    monkeypatch.setattr(codex.shutil, "which", lambda _: "/usr/bin/codex")
    monkeypatch.setattr(codex.subprocess, "run", run)


def test_codex_runs_without_keys_tools_or_content_on_the_command_line(monkeypatch):
    for name in ("OPENAI_API_KEY", "CODEX_API_KEY", "OPENAI_BASE_URL", "CODEX_ACCESS_TOKEN"):
        monkeypatch.setenv(name, "x")
    calls = []
    fake_cli(monkeypatch, calls=calls)
    result = asyncio.run(codex.complete("System", "geheimer Text", "gpt-x-terra", tools=("WebSearch",)))
    arguments, kwargs, catalog = calls[0]
    assert result["usage"] == {"input_tokens": 6, "output_tokens": 2, "cache_read_input_tokens": 4}
    assert not any(name.startswith(("OPENAI_", "CODEX_API", "CODEX_ACCESS")) for name in kwargs["env"])
    assert kwargs["input"] == "geheimer Text" and "geheimer" not in " ".join(arguments)
    assert catalog["models"][0]["shell_type"] == "disabled" and catalog["models"][0]["base_instructions"] == "System"
    for expected in ("shell_tool", "read-only", "--ignore-user-config", "forced_login_method=chatgpt", "live"):
        assert expected in arguments


@pytest.mark.parametrize("login", ["Logged in using an API key - sk-***", "Logged in using access token", "Not logged in"])
def test_other_logins_stay_blocked(monkeypatch, login):
    fake_cli(monkeypatch, login=login)
    assert codex.status(refresh=True)["connected"] is False
    with pytest.raises(RuntimeError):
        asyncio.run(codex.complete("s", "u", "gpt-x-terra"))


def test_personal_instruction_file_blocks_the_connection(monkeypatch, home):
    (home / "AGENTS.md").write_text("privat", encoding="utf-8")
    fake_cli(monkeypatch)
    assert "AGENTS.md" in codex.status(refresh=True)["message"]


def test_any_other_action_discards_the_answer(monkeypatch):
    fake_cli(monkeypatch, items=[{"type": "item.completed", "item": {"type": "command_execution"}}])
    with pytest.raises(RuntimeError, match="verworfen"):
        asyncio.run(codex.complete("s", "u", "gpt-x-terra"))


def test_chat_and_search_work_with_chatgpt(monkeypatch):
    profile()
    calls = []
    hit = {"title": "Kursleiterin", "company": "Beispiel", "location": "Bern", "score": 7, "url": "https://a.ch/1"}
    fake_cli(monkeypatch, calls=calls, items=[])
    digest = client.get("/api/assistant/context").json()["digest"]
    reply = client.post("/api/assistant/chat", json={"provider": "codex", "model": "gpt-x-terra", "messages": [{"role": "user", "content": "Hallo"}]})
    assert reply.status_code == 200, reply.text
    fake = codex.subprocess.run

    def search(arguments, **kwargs):
        done = fake(arguments, **kwargs)
        if arguments[1] == "exec":
            done.stdout = json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": json.dumps({"jobs": [hit]})}})
        return done
    monkeypatch.setattr(codex.subprocess, "run", search)
    found = client.post("/api/assistant/job-search", json={"provider": "codex", "model": "gpt-x-terra", "query": "Kurse", "context_digest": digest})
    assert found.status_code == 200, found.text
    assert found.json()["new"] == 1 and client.get("/api/jobs").json()[0]["source_name"].startswith("ChatGPT-Websuche")
    assert "live" in calls[-1][0] and "Erika" not in calls[-1][1]["input"]
