import json
import sqlite3
import zipfile

from fastapi.testclient import TestClient

from app.main import app
from app.api.routes import data_safety as routes

client = TestClient(app)


def test_delete_requires_exact_confirmation(monkeypatch):
    called = []
    monkeypatch.setattr(routes, "delete_all_local_data", lambda: called.append(True))
    response = client.request("DELETE", "/api/data/all", json={"confirmation": "delete"})
    assert response.status_code == 400
    assert called == []


def test_delete_clears_local_data_and_provider_keys(monkeypatch):
    called = []
    monkeypatch.setattr(routes, "delete_all_local_data", lambda: called.append("data"))
    monkeypatch.setattr(routes, "delete_api_key", lambda provider: called.append(provider))
    response = client.request("DELETE", "/api/data/all", json={"confirmation": "ALLE DATEN LÖSCHEN"})
    assert response.status_code == 200
    assert called == ["data", "openai", "anthropic", "gemini"]


def test_restore_rejects_non_backup(tmp_path):
    bad = tmp_path / "bad.zip"
    with zipfile.ZipFile(bad, "w") as archive:
        archive.writestr("manifest.json", json.dumps({"application": "Other", "kind": "backup", "format_version": 1}))
        archive.writestr("career_dashboard.db", b"not-a-database")
    try:
        routes.restore_backup(bad)
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 400
    else:
        raise AssertionError("Invalid backup must be rejected")


def test_export_includes_manifest_and_json(tmp_path, monkeypatch):
    from app.services import data_safety
    monkeypatch.setattr(data_safety, "database_path", lambda: tmp_path / "not-created.db")
    output = tmp_path / "export.zip"
    data_safety.create_export(output)
    with zipfile.ZipFile(output) as archive:
        assert "manifest.json" in archive.namelist()
        assert "career-os-export.json" in archive.namelist()
        payload = json.loads(archive.read("career-os-export.json"))
        assert payload["application"] == "CareerOS"


def test_backup_restore_round_trip_restores_database_and_documents(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from app.services import data_safety

    db_path = tmp_path / "career_dashboard.db"
    docs = tmp_path / "documents"
    docs.mkdir()
    (docs / "sample.txt").write_text("local document", encoding="utf-8")
    with sqlite3.connect(db_path) as connection:
        for table in ("career_profiles", "profile_versions", "companies", "jobs", "search_prompts", "source_access_logs"):
            connection.execute(f'CREATE TABLE "{table}" (id TEXT PRIMARY KEY, value TEXT)')
        connection.execute("INSERT INTO career_profiles VALUES ('profile-1', 'before')")
        connection.commit()

    monkeypatch.setattr(data_safety, "database_path", lambda: db_path)
    monkeypatch.setattr(data_safety, "settings", SimpleNamespace(documents_dir=docs))
    backup = tmp_path / "backup.zip"
    data_safety.create_backup(backup)

    with sqlite3.connect(db_path) as connection:
        connection.execute("UPDATE career_profiles SET value='after'")
        connection.commit()
    (docs / "sample.txt").write_text("changed", encoding="utf-8")

    data_safety.restore_backup(backup)
    with sqlite3.connect(db_path) as connection:
        assert connection.execute("SELECT value FROM career_profiles WHERE id='profile-1'").fetchone()[0] == "before"
    assert (docs / "sample.txt").read_text(encoding="utf-8") == "local document"
    with sqlite3.connect(db_path) as connection:
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "master_knowledge_items" in tables
    assert "committee_members" in tables
    assert "master_rules" in tables
    with sqlite3.connect(db_path) as connection:
        profile_columns = {row[1] for row in connection.execute("PRAGMA table_info(career_profiles)")}
    assert {"ikigai", "likert_assessments", "ai_reviewed_for_context"}.issubset(profile_columns)


def test_restore_rejects_zip_path_traversal(tmp_path):
    bad = tmp_path / "traversal.zip"
    with zipfile.ZipFile(bad, "w") as archive:
        archive.writestr("manifest.json", json.dumps({"application": "CareerOS", "kind": "backup", "format_version": 1}))
        archive.writestr("career_dashboard.db", b"not-a-database")
        archive.writestr("../outside.txt", "unsafe")
    try:
        routes.restore_backup(bad)
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 400
    else:
        raise AssertionError("Archive path traversal must be rejected")


def test_full_delete_clears_database_rows_and_documents(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from app.services import data_safety

    db_path = tmp_path / "career_dashboard.db"
    docs = tmp_path / "documents"
    docs.mkdir()
    (docs / "private.txt").write_text("personal data", encoding="utf-8")
    with sqlite3.connect(db_path) as connection:
        connection.execute("CREATE TABLE personal_data (id INTEGER PRIMARY KEY, value TEXT)")
        connection.execute("INSERT INTO personal_data (value) VALUES ('sensitive')")
        connection.commit()

    monkeypatch.setattr(data_safety, "database_path", lambda: db_path)
    monkeypatch.setattr(data_safety, "settings", SimpleNamespace(documents_dir=docs))
    data_safety.delete_all_local_data()

    with sqlite3.connect(db_path) as connection:
        assert connection.execute("SELECT COUNT(*) FROM personal_data").fetchone()[0] == 0
    assert list(docs.iterdir()) == []


def test_restore_rejects_corrupted_database_with_valid_manifest(tmp_path):
    bad = tmp_path / "corrupt.zip"
    with zipfile.ZipFile(bad, "w") as archive:
        archive.writestr("manifest.json", json.dumps({"application": "CareerOS", "kind": "backup", "format_version": 1}))
        archive.writestr("career_dashboard.db", b"not-a-sqlite-database")
    try:
        routes.restore_backup(bad)
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 400
    else:
        raise AssertionError("Corrupted SQLite database must be rejected")
