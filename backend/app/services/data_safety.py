from __future__ import annotations

import json
import os
import shutil
import sqlite3
import tempfile
import zipfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

from fastapi import HTTPException
from sqlalchemy import create_engine

from app.core.config import settings
from app.db.session import engine
from app.db.migrations import ensure_profile_signal_columns, ensure_cv_optimization_columns, ensure_ai_usage_table

FORMAT_VERSION = 1
MAX_ARCHIVE_BYTES = 100 * 1024 * 1024
DATABASE_NAME = "career_dashboard.db"


def database_path() -> Path:
    if not settings.database_url.startswith("sqlite:///"):
        raise HTTPException(status_code=501, detail="Datensicherung ist derzeit nur für die lokale SQLite-Datenbank verfügbar.")
    return Path(settings.database_url.removeprefix("sqlite:///")).expanduser()


def _manifest(kind: str) -> dict:
    return {
        "application": "CareerOS",
        "format_version": FORMAT_VERSION,
        "kind": kind,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "contains_api_keys": False,
    }


def _write_database_snapshot(destination: Path) -> None:
    source = database_path()
    if not source.is_file():
        # A valid empty database is useful before the first application write.
        engine.dispose()
        with closing(sqlite3.connect(destination)) as target:
            if source.exists():
                with closing(sqlite3.connect(source)) as current:
                    current.backup(target)
        return
    engine.dispose()
    with closing(sqlite3.connect(source)) as current, closing(sqlite3.connect(destination)) as target:
        current.backup(target)
    with closing(sqlite3.connect(destination)) as check:
        result = check.execute("PRAGMA integrity_check").fetchone()
        if not result or result[0] != "ok":
            raise RuntimeError("Die Datenbankkopie hat die Integritätsprüfung nicht bestanden.")


def create_backup(destination: Path) -> None:
    source = database_path()
    source.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="careeros-backup-") as temp:
        snapshot = Path(temp) / DATABASE_NAME
        _write_database_snapshot(snapshot)
        with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.write(snapshot, DATABASE_NAME)
            docs = settings.documents_dir
            if docs.exists():
                for item in docs.rglob("*"):
                    if item.is_file() and not item.is_symlink():
                        archive.write(item, (Path("documents") / item.relative_to(docs)).as_posix())
            archive.writestr("manifest.json", json.dumps(_manifest("backup"), indent=2))


def create_export(destination: Path) -> None:
    source = database_path()
    source.parent.mkdir(parents=True, exist_ok=True)
    tables: dict[str, list[dict]] = {}
    if source.is_file():
        with closing(sqlite3.connect(source)) as connection:
            connection.row_factory = sqlite3.Row
            names = [row[0] for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            )]
            for name in names:
                # Table names come only from SQLite's own schema catalog.
                quoted = '"' + name.replace('"', '""') + '"'
                tables[name] = [dict(row) for row in connection.execute(f"SELECT * FROM {quoted}")]
    payload = {
        "application": "CareerOS",
        "format_version": FORMAT_VERSION,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "data": tables,
    }
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("career-os-export.json", json.dumps(payload, ensure_ascii=False, default=str, indent=2))
        docs = settings.documents_dir
        if docs.exists():
            for item in docs.rglob("*"):
                if item.is_file() and not item.is_symlink():
                    archive.write(item, (Path("documents") / item.relative_to(docs)).as_posix())
        archive.writestr("manifest.json", json.dumps(_manifest("export"), indent=2))


def _safe_members(archive: zipfile.ZipFile) -> list[zipfile.ZipInfo]:
    members = archive.infolist()
    total = 0
    for member in members:
        path = PurePosixPath(member.filename)
        if path.is_absolute() or ".." in path.parts or "\\" in member.filename:
            raise HTTPException(status_code=400, detail="Das Archiv enthält einen ungültigen Dateipfad.")
        total += member.file_size
        if total > MAX_ARCHIVE_BYTES:
            raise HTTPException(status_code=413, detail="Das Backup ist zu gross (maximal 100 MB entpackte Daten).")
    return members


def restore_backup(upload_path: Path) -> None:
    source = database_path()
    source.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(upload_path) as archive:
        members = _safe_members(archive)
        names = {item.filename for item in members}
        if "manifest.json" not in names or DATABASE_NAME not in names:
            raise HTTPException(status_code=400, detail="Das Archiv ist kein gültiges CareerOS-Backup.")
        try:
            manifest = json.loads(archive.read("manifest.json"))
        except (ValueError, KeyError) as exc:
            raise HTTPException(status_code=400, detail="Die Backup-Metadaten sind ungültig.") from exc
        if not isinstance(manifest, dict) or manifest.get("application") != "CareerOS" or manifest.get("kind") != "backup" or manifest.get("format_version") != FORMAT_VERSION:
            raise HTTPException(status_code=400, detail="Backup-Version oder Herkunft wird nicht unterstützt.")
        with tempfile.TemporaryDirectory(prefix="careeros-restore-", dir=source.parent) as temp:
            staging = Path(temp)
            staged_db = staging / DATABASE_NAME
            staged_db.write_bytes(archive.read(DATABASE_NAME))
            try:
                with closing(sqlite3.connect(staged_db)) as check:
                    integrity = check.execute("PRAGMA integrity_check").fetchone()
                    if not integrity or integrity[0] != "ok":
                        raise HTTPException(status_code=400, detail="Die Backup-Datenbank ist beschädigt.")
                    existing_tables = {row[0] for row in check.execute(
                        "SELECT name FROM sqlite_master WHERE type='table'"
                    )}
                    required = {"career_profiles", "profile_versions", "companies", "jobs", "search_prompts", "source_access_logs"}
                    if not required.issubset(existing_tables):
                        raise HTTPException(status_code=400, detail="Die Backup-Datenbank hat nicht das erwartete CareerOS-Schema.")
            except sqlite3.DatabaseError as exc:
                raise HTTPException(status_code=400, detail="Die Backup-Datenbank ist ungültig oder beschädigt.") from exc
            staged_docs = staging / "documents"
            staged_docs.mkdir()
            for member in members:
                if member.filename.startswith("documents/") and not member.is_dir():
                    relative = PurePosixPath(member.filename).relative_to("documents")
                    target = staged_docs.joinpath(*relative.parts)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(archive.read(member))

            # Keep a recoverable copy of the current database and documents.
            rollback = staging / "pre-restore.db"
            had_database = source.exists()
            if had_database:
                with closing(sqlite3.connect(source)) as current, closing(sqlite3.connect(rollback)) as old:
                    current.backup(old)
            engine.dispose()
            docs = settings.documents_dir
            old_docs = staging / "previous-documents"
            try:
                # SQLite's backup API restores into the existing file. This avoids
                # replacing an open database file, which Windows rejects with
                # WinError 5 even when the active SQLite connection is idle.
                with closing(sqlite3.connect(staged_db)) as restored, closing(
                    sqlite3.connect(source, timeout=30)
                ) as target:
                    restored.backup(target)

                if docs.exists():
                    os.replace(docs, old_docs)
                os.replace(staged_docs, docs)
                # Older backups remain restorable; create tables introduced by newer versions.
                from app.db.base import Base
                from app import models as _models  # noqa: F401
                restored_engine = create_engine("sqlite:///" + str(source), future=True)
                try:
                    Base.metadata.create_all(bind=restored_engine)
                    ensure_profile_signal_columns(restored_engine)
                    ensure_cv_optimization_columns(restored_engine)
                    ensure_ai_usage_table(restored_engine)
                finally:
                    restored_engine.dispose()
            except Exception:
                if had_database and rollback.exists():
                    with closing(sqlite3.connect(rollback)) as previous, closing(
                        sqlite3.connect(source, timeout=30)
                    ) as target:
                        previous.backup(target)
                elif not had_database and source.exists():
                    source.unlink()
                if old_docs.exists():
                    if docs.exists():
                        shutil.rmtree(docs)
                    os.replace(old_docs, docs)
                raise


def delete_all_local_data() -> None:
    source = database_path()
    engine.dispose()
    if source.exists():
        with closing(sqlite3.connect(source)) as connection:
            connection.execute("PRAGMA foreign_keys=OFF")
            names = [row[0] for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )]
            for name in names:
                quoted = '"' + name.replace('"', '""') + '"'
                connection.execute(f"DELETE FROM {quoted}")
            connection.commit()
            connection.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            connection.execute("VACUUM")
    docs = settings.documents_dir
    if docs.exists():
        for item in docs.iterdir():
            if item.is_dir() and not item.is_symlink():
                shutil.rmtree(item)
            elif item.is_file() or item.is_symlink():
                item.unlink()
