from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine


def ensure_profile_signal_columns(engine: Engine) -> None:
    """Additive migration for Ikigai/Likert fields on existing local SQLite profiles."""
    if engine.dialect.name != "sqlite":
        return
    if "career_profiles" not in inspect(engine).get_table_names():
        return
    columns = {column["name"] for column in inspect(engine).get_columns("career_profiles")}
    with engine.begin() as connection:
        if "ikigai" not in columns:
            connection.execute(text("ALTER TABLE career_profiles ADD COLUMN ikigai JSON NOT NULL DEFAULT '{}'"))
        if "likert_assessments" not in columns:
            connection.execute(text("ALTER TABLE career_profiles ADD COLUMN likert_assessments JSON NOT NULL DEFAULT '[]'"))
        if "ai_reviewed_for_context" not in columns:
            connection.execute(text("ALTER TABLE career_profiles ADD COLUMN ai_reviewed_for_context BOOLEAN NOT NULL DEFAULT 0"))


def ensure_job_rating_columns(engine: Engine) -> None:
    """Additive migration for ratings and explainable AI evaluation metadata."""
    if engine.dialect.name != "sqlite" or "jobs" not in inspect(engine).get_table_names():
        return
    columns = {column["name"] for column in inspect(engine).get_columns("jobs")}
    additions = {
        "ai_fit_score": "INTEGER",
        "user_rating": "INTEGER",
        "ai_fit_rationale": "TEXT",
        "ai_fit_details": "JSON",
        "ai_fit_provider": "VARCHAR(30)",
        "ai_fit_model": "VARCHAR(120)",
        "ai_fit_evaluated_at": "DATETIME",
    }
    with engine.begin() as connection:
        for column, sql_type in additions.items():
            if column not in columns:
                connection.execute(text(f"ALTER TABLE jobs ADD COLUMN {column} {sql_type}"))



def ensure_application_follow_up_columns(engine: Engine) -> None:
    """Additive migration for the four-category application workflow."""
    if engine.dialect.name != "sqlite" or "applications" not in inspect(engine).get_table_names():
        return
    columns = {column["name"] for column in inspect(engine).get_columns("applications")}
    additions = {
        "follow_up_anchor_at": "DATETIME",
        "last_follow_up_at": "DATETIME",
    }
    with engine.begin() as connection:
        for column, sql_type in additions.items():
            if column not in columns:
                connection.execute(text(f"ALTER TABLE applications ADD COLUMN {column} {sql_type}"))
        connection.execute(text("""
            UPDATE applications
            SET status = CASE
                WHEN status IN ('Archiviert') THEN 'Archiviert'
                WHEN status IN ('Angebot', 'Angenommen') THEN 'Angebote'
                WHEN status IN ('Gesendet', 'Rückmeldung erhalten', 'Interview', 'Zweites Interview') THEN 'Im Rennen'
                ELSE 'Speichern'
            END
            WHERE status IN ('Potenziell', 'Interessant', 'Geplant', 'In Vorbereitung', 'Gesendet', 'Rückmeldung erhalten', 'Interview', 'Zweites Interview', 'Angebot', 'Angenommen', 'Abgelehnt', 'Zurückgezogen')
        """))
        connection.execute(text("UPDATE applications SET follow_up_anchor_at = applied_at WHERE status = 'Im Rennen' AND follow_up_anchor_at IS NULL AND applied_at IS NOT NULL"))


def ensure_cv_optimization_columns(engine: Engine) -> None:
    """Add local export snapshots and private placeholder maps to existing CV drafts."""
    if engine.dialect.name != "sqlite" or "cv_optimization_drafts" not in inspect(engine).get_table_names():
        return
    columns = {column["name"] for column in inspect(engine).get_columns("cv_optimization_drafts")}
    additions = {
        "export_source_content": "TEXT NOT NULL DEFAULT ''",
        "private_placeholder_map": "JSON NOT NULL DEFAULT '{}'",
    }
    with engine.begin() as connection:
        for column, sql_type in additions.items():
            if column not in columns:
                connection.execute(text(f"ALTER TABLE cv_optimization_drafts ADD COLUMN {column} {sql_type}"))


def ensure_ai_usage_table(engine: Engine) -> None:
    """Create local, payload-free AI usage telemetry for existing installations."""
    from app.models.ai_usage import AIUsageEvent

    AIUsageEvent.__table__.create(bind=engine, checkfirst=True)
    if engine.dialect.name == "sqlite":
        columns = {column["name"] for column in inspect(engine).get_columns("ai_usage_events")}
        additions = {
            "cache_write_tokens": "INTEGER",
            "cost_estimate_usd": "FLOAT",
            "pricing_version": "VARCHAR(32)",
        }
        with engine.begin() as connection:
            for column, sql_type in additions.items():
                if column not in columns:
                    connection.execute(text(f"ALTER TABLE ai_usage_events ADD COLUMN {column} {sql_type}"))


def ensure_assistant_conversation_columns(engine: Engine) -> None:
    """Add compact summary storage to existing local chat databases without data loss."""
    if engine.dialect.name != "sqlite" or "assistant_conversations" not in inspect(engine).get_table_names():
        return
    columns = {column["name"] for column in inspect(engine).get_columns("assistant_conversations")}
    if "summary" not in columns:
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE assistant_conversations ADD COLUMN summary TEXT NOT NULL DEFAULT ''"))
