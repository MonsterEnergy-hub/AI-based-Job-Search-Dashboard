from sqlalchemy import create_engine, inspect, text

from app.db.migrations import ensure_ai_usage_table


def test_ai_usage_migration_adds_cache_and_pricing_columns_to_existing_sqlite_db():
    engine = create_engine("sqlite://")
    try:
        with engine.begin() as connection:
            connection.execute(text("""
                CREATE TABLE ai_usage_events (
                    id VARCHAR(36) PRIMARY KEY,
                    task VARCHAR(40) NOT NULL,
                    provider VARCHAR(30) NOT NULL,
                    model VARCHAR(120) NOT NULL,
                    input_tokens INTEGER,
                    output_tokens INTEGER,
                    cached_input_tokens INTEGER,
                    estimated_input_tokens INTEGER,
                    duration_ms INTEGER,
                    usage_source VARCHAR(20) NOT NULL,
                    created_at DATETIME NOT NULL
                )
            """))
        ensure_ai_usage_table(engine)
        columns = {column["name"] for column in inspect(engine).get_columns("ai_usage_events")}
        assert {"cache_write_tokens", "cost_estimate_usd", "pricing_version"} <= columns
    finally:
        engine.dispose()
