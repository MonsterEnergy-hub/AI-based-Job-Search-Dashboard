from __future__ import annotations

import asyncio
import os
from typing import Any

import httpx

from app.services import claude_code, codex

PROVIDERS = {
    "openai": {"label": "OpenAI", "env": "OPENAI_API_KEY", "url": "https://api.openai.com/v1/models"},
    "anthropic": {"label": "Claude", "env": "ANTHROPIC_API_KEY", "url": "https://api.anthropic.com/v1/models"},
    "gemini": {"label": "Gemini", "env": "GEMINI_API_KEY", "url": "https://generativelanguage.googleapis.com/v1beta/models"},
}
def _service_name() -> str:
    """Allow isolated local test profiles without touching the production keychain entries."""
    return os.getenv("CAREEROS_KEYRING_SERVICE", "careeros")


def _keyring():
    try:
        import keyring
        return keyring
    except Exception:
        return None


def get_api_key(provider: str) -> str | None:
    if provider not in PROVIDERS:
        return None
    stored = None
    backend = _keyring()
    if backend:
        try:
            stored = backend.get_password(_service_name(), provider)
        except Exception:
            stored = None
    return stored or os.getenv(PROVIDERS[provider]["env"])


def save_api_key(provider: str, api_key: str) -> None:
    if provider not in PROVIDERS:
        raise ValueError("Unbekannter KI-Anbieter.")
    backend = _keyring()
    if not backend:
        raise RuntimeError("Der sichere lokale Schlüsselbund ist nicht verfügbar.")
    backend.set_password(_service_name(), provider, api_key)


def delete_api_key(provider: str) -> bool:
    """Delete an app-managed key and report whether deletion could be verified."""
    if provider not in PROVIDERS:
        return False
    backend = _keyring()
    if backend is None:
        return False
    try:
        if not backend.get_password(_service_name(), provider):
            return True
        backend.delete_password(_service_name(), provider)
        return not bool(backend.get_password(_service_name(), provider))
    except Exception:
        return False


def provider_status() -> list[dict[str, Any]]:
    backend = _keyring()
    subscription = claude_code.status()
    statuses = [{
        "id": claude_code.PROVIDER_ID,
        "name": "Claude (dein Abo)",
        "connected": subscription["connected"],
        "storage": "Claude-Code-Anmeldung" if subscription["connected"] else "Nicht verbunden",
        "message": subscription["message"],
    }]
    chatgpt = codex.status()
    statuses.append({
        "id": codex.PROVIDER_ID,
        "name": "ChatGPT (dein Abo)",
        "connected": chatgpt["connected"],
        "storage": "Codex-Anmeldung" if chatgpt["connected"] else "Nicht verbunden",
        "message": chatgpt["message"],
    })
    for provider, config in PROVIDERS.items():
        key_from_keyring = False
        if backend:
            try:
                key_from_keyring = bool(backend.get_password(_service_name(), provider))
            except Exception:
                key_from_keyring = False
        env_key = bool(os.getenv(config["env"]))
        statuses.append({
            "id": provider,
            "name": config["label"],
            "connected": key_from_keyring or env_key,
            "storage": (
                "Betriebssystem-Schlüsselbund" if key_from_keyring
                else "Umgebungsvariable" if env_key
                else "Nicht verbunden"
            ),
        })
    return statuses


async def test_provider(provider: str) -> dict[str, Any]:
    if provider == claude_code.PROVIDER_ID:
        current = await asyncio.to_thread(claude_code.status, refresh=True)
        return {"success": current["connected"], "message": current["message"]}
    if provider == codex.PROVIDER_ID:
        current = await asyncio.to_thread(codex.status, refresh=True)
        return {"success": current["connected"], "message": current["message"]}
    if provider not in PROVIDERS:
        raise ValueError("Unbekannter KI-Anbieter.")
    key = get_api_key(provider)
    if not key:
        return {"success": False, "message": "Kein API-Schlüssel hinterlegt."}
    config = PROVIDERS[provider]
    headers = {}
    if provider == "openai":
        headers["Authorization"] = f"Bearer {key}"
    elif provider == "anthropic":
        headers.update({"x-api-key": key, "anthropic-version": "2023-06-01"})
    else:
        # Keep API keys out of URLs, which may be retained in request logs.
        headers["x-goog-api-key"] = key
    try:
        async with httpx.AsyncClient(timeout=12.0, follow_redirects=False, trust_env=False) as client:
            response = await client.get(config["url"], headers=headers)
        if response.status_code == 200:
            return {"success": True, "message": "Verbindung erfolgreich. Der API-Schlüssel ist gültig."}
        if response.status_code in (401, 403):
            return {"success": False, "message": "Der Anbieter hat den API-Schlüssel abgelehnt. Bitte Schlüssel und Berechtigungen prüfen."}
        return {"success": False, "message": f"Anbieter antwortet mit HTTP {response.status_code}. Verbindung konnte nicht bestätigt werden."}
    except httpx.HTTPError:
        return {"success": False, "message": "Anbieter ist momentan nicht erreichbar. Bitte Internetverbindung prüfen."}
