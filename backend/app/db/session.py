from pathlib import Path
import shutil

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import ROOT_DIR, settings


if settings.database_url.startswith("sqlite:///"):
    database_path = Path(settings.database_url.removeprefix("sqlite:///")).expanduser()
    database_path.parent.mkdir(parents=True, exist_ok=True)

    # One-time, non-destructive migration from the previous project-local DB.
    legacy_database = ROOT_DIR / "data" / "career_dashboard.db"
    default_database = settings.data_dir / "career_dashboard.db"
    using_default_location = settings.database_url == f"sqlite:///{default_database}"
    if (
        using_default_location
        and not database_path.exists()
        and legacy_database.is_file()
        and legacy_database.resolve() != database_path.resolve()
    ):
        shutil.copy2(legacy_database, database_path)

    settings.documents_dir.mkdir(parents=True, exist_ok=True)

connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
