from datetime import datetime, timezone

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.ai_usage import AIUsageEvent

engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base.metadata.create_all(bind=engine)
client = TestClient(app)


def override_get_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


def test_usage_summary_aggregates_tokens_and_duration_without_payload_data():
    previous = app.dependency_overrides.get(get_db)
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = override_get_db
    try:
        db = TestingSession()
        db.add_all([
            AIUsageEvent(task="job_evaluation", provider="openai", model="gpt-test",
                         input_tokens=1_000, output_tokens=200, cached_input_tokens=400, cache_write_tokens=100,
                         estimated_input_tokens=None, duration_ms=800, usage_source="provider"),
            AIUsageEvent(task="job_evaluation", provider="openai", model="gpt-test",
                         input_tokens=2_000, output_tokens=300, cached_input_tokens=1_000, cache_write_tokens=200,
                         estimated_input_tokens=None, duration_ms=1_200, usage_source="provider"),
            AIUsageEvent(task="cv_optimization", provider="anthropic", model="claude-sonnet-5-6",
                         input_tokens=1_000, output_tokens=100, cached_input_tokens=500, cache_write_tokens=200,
                         estimated_input_tokens=None, duration_ms=1_000, usage_source="provider",
                         cost_estimate_usd=0.00355, pricing_version="2026-12-23"),
        ])
        db.commit()
        db.close()

        response = client.get("/api/ai-usage/summary?days=30")
        assert response.status_code == 200
        result = response.json()
        assert result["requests"] == 3
        assert result["reported_input_tokens"] == 4_000
        assert result["cached_input_tokens"] == 1_900
        assert result["cache_write_tokens"] == 500
        assert result["average_duration_ms"] == 1_000
        assert result["groups"][0]["average_duration_ms"] == 1_000
        assert result["cost_estimate_usd"] == 0.00355
        assert result["priced_requests"] == 1
        assert result["unpriced_requests"] == 2
        assert "prompt" not in str(result).casefold()
    finally:
        if previous is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = previous
