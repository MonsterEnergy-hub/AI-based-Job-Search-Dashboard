import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def test_frontend_dev_and_production_servers_bind_loopback_only():
    package = json.loads((ROOT / "web" / "package.json").read_text(encoding="utf-8"))
    assert "--hostname 127.0.0.1" in package["scripts"]["dev"]
    assert "--hostname 127.0.0.1" in package["scripts"]["start"]


def test_backend_launchers_bind_loopback_only():
    for relative in ("launch.command", "start-windows.ps1"):
        content = (ROOT / relative).read_text(encoding="utf-8")
        assert "127.0.0.1" in content
        assert "--host" in content


def test_backend_restricts_host_and_browser_origins():
    source = (ROOT / "backend" / "app" / "main.py").read_text(encoding="utf-8")
    assert 'allowed_hosts=["127.0.0.1", "localhost", "[::1]", "testserver"]' in source
    assert "LOCAL_FRONTEND_ORIGINS" in source
    assert 'fetch_site == "cross-site"' in source
