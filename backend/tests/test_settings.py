from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from app.db.base import Base
from app.main import app
from app.api.routes import settings as settings_routes
from app.models.master_knowledge import CommitteeMember, MasterKnowledgeItem, MasterRule
from app.models.profile import CareerProfile
from app.services.master_knowledge import DEFAULT_COMMITTEE, DEFAULT_RULES, reset_master_knowledge_settings

client = TestClient(app)


def test_reset_restores_defaults_and_preserves_personal_knowledge():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine, tables=[
        CommitteeMember.__table__,
        MasterKnowledgeItem.__table__,
        MasterRule.__table__,
        CareerProfile.__table__,
    ])
    with Session(engine) as db:
        db.add(CommitteeMember(
            role_key="custom_role", name="Benutzerrolle", perspective="Eigene Perspektive",
            instructions="Eigene Anweisung", enabled=False, sort_order=1,
        ))
        db.add(MasterRule(
            rule_key="custom_rule", title="Eigene Regel",
            instructions="Eigene Anweisung", enabled=False,
        ))
        db.add(MasterKnowledgeItem(
            id="knowledge-1", title="Privates Dokument", source_type="manual",
            original_content="Lokaler Originaltext", ai_safe_content="Bereinigter Text",
            private_values={}, findings=[], tags=[], reviewed_for_ai=True, active=False,
        ))
        db.add(CareerProfile(full_name="Testperson", ai_reviewed_for_context=True))
        db.commit()

        reset_master_knowledge_settings(db)

        members = db.scalars(select(CommitteeMember)).all()
        rules = db.scalars(select(MasterRule)).all()
        items = db.scalars(select(MasterKnowledgeItem)).all()

        assert len(members) == len(DEFAULT_COMMITTEE)
        assert len(rules) == len(DEFAULT_RULES)
        assert "custom_role" not in {member.role_key for member in members}
        assert "custom_rule" not in {rule.rule_key for rule in rules}
        assert [item.id for item in items] == ["knowledge-1"]
        assert items[0].original_content == "Lokaler Originaltext"
        assert items[0].reviewed_for_ai is False
        assert items[0].active is True
        profile = db.scalar(select(CareerProfile))
        assert profile is not None
        assert profile.full_name == "Testperson"
        assert profile.ai_reviewed_for_context is False


def test_settings_reset_requires_exact_confirmation(monkeypatch):
    calls = []
    monkeypatch.setattr(settings_routes, "reset_master_knowledge_settings", lambda db: calls.append("settings"))
    monkeypatch.setattr(settings_routes, "delete_api_key", lambda provider: (calls.append(provider) or True))
    response = client.post("/api/settings/reset", json={"confirmation": "RESET"})
    assert response.status_code == 422
    assert calls == []


def test_settings_reset_clears_managed_keys_and_reports_external_env(monkeypatch):
    calls = []
    monkeypatch.setattr(settings_routes, "reset_master_knowledge_settings", lambda db: calls.append("settings"))
    monkeypatch.setattr(settings_routes, "delete_api_key", lambda provider: (calls.append(provider) or True))
    monkeypatch.setattr(settings_routes, "provider_status", lambda: [
        {"name": "OpenAI", "storage": "Umgebungsvariable"},
        {"name": "Claude", "storage": "Nicht verbunden"},
        {"name": "Gemini", "storage": "Nicht verbunden"},
    ])

    response = client.post(
        "/api/settings/reset",
        json={"confirmation": "EINSTELLUNGEN ZURÜCKSETZEN"},
    )

    assert response.status_code == 200
    assert calls == ["settings", "openai", "anthropic", "gemini"]
    payload = response.json()
    assert payload["environment_providers_retained"] == ["OpenAI"]
    assert payload["keyring_providers_not_cleared"] == []
    assert payload["profile_preserved"] is True
    assert payload["knowledge_documents_preserved"] is True
    assert payload["ai_approvals_reset"] is True
    assert payload["application_data_preserved"] is True


def test_keyring_service_can_be_isolated_for_local_testing(monkeypatch):
    from app.services.ai_providers import _service_name

    monkeypatch.setenv("CAREEROS_KEYRING_SERVICE", "careeros-ux-test")
    assert _service_name() == "careeros-ux-test"

    monkeypatch.delenv("CAREEROS_KEYRING_SERVICE")
    assert _service_name() == "careeros"
