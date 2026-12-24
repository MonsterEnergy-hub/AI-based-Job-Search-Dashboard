"""Version A: Claude über das lokal installierte Claude Code und die eigene Claude-Anmeldung.

Es wird nie ein API-Schlüssel verwendet. Alle Zugangsdaten, die Claude Code gegenüber der
Abo-Anmeldung bevorzugen würde, werden aus der Prozessumgebung entfernt, und ohne bestätigte
claude.ai-Anmeldung wird nichts übertragen (fail closed). CareerOS liest oder speichert die
Anmeldung selbst nicht. Nur für die persönliche Nutzung auf dem eigenen Gerät gedacht.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

PROVIDER_ID = "claude_code"
MODELS = ["haiku", "sonnet", "opus"]
# Sparsame Vorgaben: Das kleine Modell bewertet, das mittlere schreibt und sucht.
DEFAULT_MODELS = {"job_evaluation": "haiku", "cv_optimization": "sonnet", "chat": "sonnet"}
ALLOWED_TOOLS = {"WebSearch"}
MAX_OUTPUT = 512_000
STATUS_TTL_SECONDS = 60

_BLOCKED_EXACT = {"CLAUDE_CONFIG_PROFILE", "CLAUDECODE"}
_BLOCKED_PREFIXES = ("ANTHROPIC_", "CLAUDE_CODE_USE_", "AWS_BEARER_TOKEN_BEDROCK")
_FENCE = re.compile(r"\A\s*```(?:json)?\s*\n(.*)\n```\s*\Z", re.DOTALL)
_status_cache: tuple[float, dict] | None = None


def subscription_environment(source: dict[str, str] | None = None) -> dict[str, str]:
    """Umgebung ohne API-Schlüssel, Gateways und Cloud-Anbieter."""
    env = os.environ if source is None else source
    return {
        key: value for key, value in env.items()
        if key.upper() not in _BLOCKED_EXACT and not key.upper().startswith(_BLOCKED_PREFIXES)
    }


def _binary() -> str | None:
    return shutil.which("claude")


def _run(arguments: list[str], *, stdin: str, timeout: float, cwd: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        arguments, input=stdin, capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=timeout, cwd=cwd, env=subscription_environment(), check=False,
    )


def _read_status() -> dict:
    binary = _binary()
    if not binary:
        return {"installed": False, "connected": False,
                "message": "Claude Code ist auf diesem Computer nicht installiert."}
    try:
        with tempfile.TemporaryDirectory(prefix="careeros-") as folder:
            result = _run([binary, "auth", "status"], stdin="", timeout=15, cwd=folder)
        data = json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, ValueError):
        return {"installed": True, "connected": False,
                "message": "Der Anmeldestatus von Claude Code konnte nicht gelesen werden."}
    if not isinstance(data, dict) or data.get("loggedIn") is not True:
        return {"installed": True, "connected": False,
                "message": "Claude Code ist nicht angemeldet. Führe im Terminal «claude auth login» aus."}
    # Auch bei «claude.ai» kann ein hinterlegter Schlüssel aktiv sein; dann würde die API abgerechnet.
    if data.get("authMethod") != "claude.ai" or data.get("apiKeySource") or not data.get("subscriptionType"):
        return {"installed": True, "connected": False,
                "message": "Claude Code ist nicht mit deinem Claude-Abo angemeldet. Um API-Kosten zu vermeiden, bleibt die Verbindung gesperrt."}
    return {"installed": True, "connected": True,
            "message": "Mit deinem Claude-Abo verbunden. Es wird kein API-Schlüssel verwendet."}


def status(*, refresh: bool = False) -> dict:
    global _status_cache
    now = time.monotonic()
    if not refresh and _status_cache and now - _status_cache[0] < STATUS_TTL_SECONDS:
        return _status_cache[1]
    value = _read_status()
    _status_cache = (now, value)
    return value


def _complete_sync(system: str, user: str, model: str, tools: tuple[str, ...], timeout: float) -> dict:
    current = status(refresh=True)
    if not current["connected"]:
        raise RuntimeError(current["message"])
    # Leerer Arbeitsordner: keine CLAUDE.md, keine Projektdateien. Prompts gehen über Datei und
    # stdin, damit weder Prozessliste noch Windows-Befehlszeile persönliche Inhalte enthalten.
    with tempfile.TemporaryDirectory(prefix="careeros-") as folder:
        system_file = Path(folder) / "system.txt"
        system_file.write_text(system, encoding="utf-8")
        arguments = [
            _binary() or "claude", "-p", "--output-format", "json", "--model", model,
            "--system-prompt-file", str(system_file), "--restricted", "--safe-mode",
            "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence",
            "--tools", ",".join(tools),
        ]
        if tools:
            arguments += ["--allowedTools", ",".join(tools)]
        try:
            result = _run(arguments, stdin=user, timeout=timeout, cwd=folder)
        except subprocess.TimeoutExpired:
            raise RuntimeError("Claude hat nicht rechtzeitig geantwortet. Bitte versuche es mit einer kleineren Anfrage.") from None
        except OSError:
            raise RuntimeError("Claude Code konnte nicht gestartet werden.") from None
    if len(result.stdout) > MAX_OUTPUT:
        raise RuntimeError("Die Antwort von Claude überschreitet das Sicherheitslimit.")
    try:
        data = json.loads(result.stdout)
    except ValueError:
        raise RuntimeError("Claude Code hat keine auswertbare Antwort geliefert.") from None
    if not isinstance(data, dict) or data.get("is_error") or not isinstance(data.get("result"), str):
        detail = str(data.get("result") or "").casefold() if isinstance(data, dict) else ""
        if "limit" in detail:
            raise RuntimeError("Das Kontingent deines Claude-Abos ist aufgebraucht. Bitte warte bis zum nächsten Reset.")
        raise RuntimeError("Claude konnte die Anfrage nicht abschliessen. Bitte prüfe Anmeldung und Modell.")
    text = data["result"]
    fenced = _FENCE.match(text)
    usage = data.get("usage")
    return {"content": [{"type": "text", "text": fenced.group(1) if fenced else text}],
            "usage": usage if isinstance(usage, dict) else {}}


async def complete(system: str, user: str, model: str, *, tools: tuple[str, ...] = (), timeout: float = 180) -> dict:
    """Einmalige Anfrage im Antwortformat der Anthropic-API."""
    if model not in MODELS:
        raise ValueError("Unbekanntes Claude-Modell.")
    if not set(tools) <= ALLOWED_TOOLS:
        raise ValueError("Dieses Werkzeug ist für CareerOS nicht freigegeben.")
    return await asyncio.to_thread(_complete_sync, system, user, model, tools, timeout)
