"""Version A: ChatGPT über das lokal installierte Codex CLI und die eigene ChatGPT-Anmeldung.

Es wird nie ein API-Schlüssel verwendet: Schlüssel und abweichende Endpunkte werden aus der
Prozessumgebung entfernt, und ohne bestätigte ChatGPT-Anmeldung wird nichts übertragen.

Codex ist ein Programmier-Assistent mit Zugriff auf Terminal und Dateien. CareerOS nimmt ihm diese
Werkzeuge (eigener Modellkatalog, abgeschaltete Funktionen, leerer Arbeitsordner, nur lesende
Sandbox). Übrig bleibt die Websuche. Meldet Codex trotzdem eine andere Aktion, wird die Antwort
verworfen. Nur für die persönliche Nutzung auf dem eigenen Gerät gedacht.
"""
from __future__ import annotations

import asyncio
import json
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

PROVIDER_ID = "codex"
ALLOWED_TOOLS = {"WebSearch"}
MAX_OUTPUT = 2_000_000
STATUS_TTL_SECONDS = 60
# Funktionen, die Codex Werkzeuge geben würden. Nur abschalten, was die installierte Version kennt.
DISABLED_FEATURES = (
    "shell_tool", "unified_exec", "unified_exec_tty", "shell_snapshot", "code_mode_host", "code_mode_interrupt",
    "multi_agent", "apps", "plugins", "plugin_sharing", "remote_plugin", "hooks", "goals", "tool_suggest",
    "browser_use", "browser_use_external", "browser_use_full_cdp_access", "browser_annotation_api",
    "in_app_browser", "computer_use", "image_generation", "view_image", "sleep_tool", "workspace_dependencies",
    "skill_mcp_dependency_install", "incremental_exec_tools", "auth_elicitation", "daemon_auto_start",
    "guardian_approval", "external_agent_memory_import",
)
_ALLOWED_ITEMS = {"agent_message", "reasoning", "web_search", "error"}
_BLOCKED_PREFIXES = ("OPENAI_", "AZURE_OPENAI_", "CODEX_")
_status_cache: tuple[float, dict] | None = None


def subscription_environment(source: dict[str, str] | None = None) -> dict[str, str]:
    """Umgebung ohne API-Schlüssel und fremde Endpunkte; CODEX_HOME (Anmeldung) bleibt."""
    env = os.environ if source is None else source
    return {
        key: value for key, value in env.items()
        if key.upper() == "CODEX_HOME" or not key.upper().startswith(_BLOCKED_PREFIXES)
    }


def _binary() -> str | None:
    return shutil.which("codex")


def _run(arguments: list[str], *, stdin: str, timeout: float, cwd: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        arguments, input=stdin, capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=timeout, cwd=cwd, env=subscription_environment(), check=False,
    )


def _read_status() -> dict:
    binary = _binary()
    if not binary:
        return {"installed": False, "connected": False, "message": "Codex CLI ist auf diesem Computer nicht installiert."}
    # Codex hängt persönliche Anweisungen an jede Anfrage; das lässt sich nicht abschalten.
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    for name in ("AGENTS.md", "AGENTS.override.md"):
        try:
            blocked = (home / name).is_file() and (home / name).read_text(encoding="utf-8", errors="replace").strip()
        except OSError:
            blocked = True
        if blocked:
            return {"installed": True, "connected": False,
                    "message": f"Codex würde deine persönliche Datei {name} mitsenden. Benenne sie um ({home / name}), dann kann CareerOS ChatGPT nutzen."}
    try:
        with tempfile.TemporaryDirectory(prefix="careeros-") as folder:
            result = _run([binary, "login", "status"], stdin="", timeout=15, cwd=folder)
    except (OSError, subprocess.SubprocessError):
        return {"installed": True, "connected": False, "message": "Der Anmeldestatus von Codex konnte nicht gelesen werden."}
    lines = {line.strip() for line in (result.stdout + "\n" + result.stderr).splitlines()}
    # Exakter Vergleich: Anmeldungen mit API-Schlüssel oder Token würden anders abgerechnet.
    if result.returncode != 0 or "Logged in using ChatGPT" not in lines:
        return {"installed": True, "connected": False,
                "message": "Codex ist nicht mit deinem ChatGPT-Abo angemeldet. Führe im Terminal «codex login» aus und wähle «Sign in with ChatGPT»."}
    return {"installed": True, "connected": True, "message": "Mit deinem ChatGPT-Abo verbunden. Es wird kein API-Schlüssel verwendet."}


def status(*, refresh: bool = False) -> dict:
    global _status_cache
    now = time.monotonic()
    if not refresh and _status_cache and now - _status_cache[0] < STATUS_TTL_SECONDS:
        return _status_cache[1]
    value = _read_status()
    _status_cache = (now, value)
    return value


def _catalog(folder: str) -> list[dict]:
    """Die Modellliste, die das installierte Codex selbst mitbringt."""
    try:
        result = _run([_binary() or "codex", "debug", "models", "--bundled"], stdin="", timeout=30, cwd=folder)
        models = json.loads(result.stdout)["models"]
        return [model for model in models if isinstance(model, dict) and isinstance(model.get("slug"), str)]
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
        raise RuntimeError("Die Modellliste von Codex konnte nicht gelesen werden. Bitte aktualisiere Codex CLI.") from None


def models() -> list[str]:
    """Wählbare Modelle; das sparsamere mittlere oder kleine zuerst."""
    with tempfile.TemporaryDirectory(prefix="careeros-") as folder:
        names = [model["slug"] for model in _catalog(folder) if model.get("visibility") == "list"]
    return sorted(names, key=lambda name: 0 if name.endswith("-terra") else 1 if name.endswith("-luna") else 2)


def _restrict(model: dict, system: str) -> dict:
    return {**model, "base_instructions": system, "model_messages": None, "shell_type": "disabled", "tool_mode": None,
            "multi_agent_version": None, "apply_patch_tool_type": None, "experimental_supported_tools": [],
            "supports_search_tool": False, "supports_experimental_context": False, "use_responses_lite": False,
            "node_repl_disabled": True, "include_skills_usage_instructions": False,
            "include_plugin_usage_instructions": False, "include_apps_usage_instructions": False}


def _disabled(folder: str) -> list[str]:
    result = _run([_binary() or "codex", "features", "list"], stdin="", timeout=30, cwd=folder)
    known = {line.split()[0] for line in result.stdout.splitlines() if line.strip()}
    if "shell_tool" not in known:
        raise RuntimeError("Diese Codex-Version lässt sich nicht sicher einschränken. Bitte aktualisiere Codex CLI.")
    return [argument for name in DISABLED_FEATURES if name in known for argument in ("--disable", name)]


def _parse(output: str) -> tuple[str, dict]:
    text, usage, failure = "", {}, ""
    for line in output.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict):
            continue
        item = event.get("item") if isinstance(event.get("item"), dict) else None
        if item is not None:
            if item.get("type") not in _ALLOWED_ITEMS:
                raise RuntimeError("Codex wollte mehr tun als im Web suchen. Die Antwort wurde verworfen.")
            if item.get("type") == "agent_message" and event.get("type") == "item.completed":
                text = str(item.get("text") or "")
        if event.get("type") == "turn.completed" and isinstance(event.get("usage"), dict):
            usage = event["usage"]
        if event.get("type") in ("turn.failed", "error"):
            failure = json.dumps(event).casefold()
    if failure and not text:
        if "limit" in failure or "quota" in failure:
            raise RuntimeError("Das Kontingent deines ChatGPT-Abos ist aufgebraucht. Bitte warte bis zum nächsten Reset.")
        raise RuntimeError("ChatGPT konnte die Anfrage nicht abschliessen. Bitte prüfe Anmeldung und Modell.")
    if not text:
        raise RuntimeError("Codex hat keine auswertbare Antwort geliefert.")
    return text, usage


def _complete_sync(system: str, user: str, model: str, tools: tuple[str, ...], timeout: float) -> dict:
    current = status(refresh=True)
    if not current["connected"]:
        raise RuntimeError(current["message"])
    # Leerer Arbeitsordner; Inhalte gehen über Datei und stdin, nie über die Befehlszeile.
    with tempfile.TemporaryDirectory(prefix="careeros-") as folder:
        entry = next((item for item in _catalog(folder) if item["slug"] == model), None)
        if entry is None:
            raise ValueError("Unbekanntes ChatGPT-Modell.")
        catalog = Path(folder) / "catalog.json"
        catalog.write_text(json.dumps({"models": [_restrict(entry, system)]}), encoding="utf-8")
        workspace = Path(folder) / "leer"
        workspace.mkdir()
        settings = (
            "approval_policy=never", "forced_login_method=chatgpt", f"model_catalog_json={catalog.as_posix()}",
            "include_permissions_instructions=false", "include_environment_context=false",
            "include_collaboration_mode_instructions=false", "skills.include_instructions=false",
            "project_doc_max_bytes=0",
        )
        try:
            arguments = [
                _binary() or "codex", "exec", "--json", "--ephemeral", "--ignore-user-config", "--ignore-rules",
                "--strict-config", "--skip-git-repo-check", "--sandbox", "read-only", "--cd", str(workspace),
                "--model", model, "--web-search", "live" if "WebSearch" in tools else "disabled",
                *_disabled(folder), *(part for setting in settings for part in ("-c", setting)), "-",
            ]
            result = _run(arguments, stdin=user, timeout=timeout, cwd=str(workspace))
        except subprocess.TimeoutExpired:
            raise RuntimeError("ChatGPT hat nicht rechtzeitig geantwortet. Bitte versuche es mit einer kleineren Anfrage.") from None
        except OSError:
            raise RuntimeError("Codex CLI konnte nicht gestartet werden.") from None
    if len(result.stdout) > MAX_OUTPUT:
        raise RuntimeError("Die Antwort von ChatGPT überschreitet das Sicherheitslimit.")
    text, usage = _parse(result.stdout)
    cached = int(usage.get("cached_input_tokens") or 0)
    return {"content": [{"type": "text", "text": text}], "usage": {
        "input_tokens": max(0, int(usage.get("input_tokens") or 0) - cached),
        "output_tokens": int(usage.get("output_tokens") or 0), "cache_read_input_tokens": cached,
    }}


async def complete(system: str, user: str, model: str, *, tools: tuple[str, ...] = (), timeout: float = 180) -> dict:
    """Einmalige Anfrage im gleichen Antwortformat wie bei Claude."""
    if not set(tools) <= ALLOWED_TOOLS:
        raise ValueError("Dieses Werkzeug ist für CareerOS nicht freigegeben.")
    return await asyncio.to_thread(_complete_sync, system, user, model, tools, timeout)
