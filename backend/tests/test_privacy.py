import pytest

from fastapi.testclient import TestClient

from app.main import app
from app.services.privacy import redact_personal_data, require_reviewed_redacted_text

client = TestClient(app)


def test_redacts_email_and_phone():
    result = redact_personal_data("Kontakt: jane@example.com, Tel. +41 79 123 45 67")
    assert "jane@example.com" not in result["redacted_text"]
    assert "+41 79 123 45 67" not in result["redacted_text"]
    assert "[EMAIL_1]" in result["redacted_text"]
    assert "[PHONE_1]" in result["redacted_text"]
    assert result["requires_manual_review"] is True


def test_redacts_user_supplied_name_and_address():
    result = redact_personal_data(
        "Jane Example, Musterstrasse 12, 8000 Zürich",
        {"name": ["Jane Example"], "address": ["Musterstrasse 12"]},
    )
    assert "Jane Example" not in result["redacted_text"]
    assert "Musterstrasse 12" not in result["redacted_text"]
    assert "[NAME_1]" in result["redacted_text"]
    assert "[STREET_ADDRESS_1]" in result["redacted_text"]
    assert "[POSTAL_ADDRESS_1]" in result["redacted_text"]


def test_same_value_uses_same_placeholder():
    result = redact_personal_data("mail jane@example.com or jane@example.com")
    assert result["redacted_text"].count("[EMAIL_1]") == 2


def test_ai_gate_requires_explicit_review():
    with pytest.raises(ValueError, match="manuell geprüft"):
        require_reviewed_redacted_text("Only anonymized text", confirmed_by_user=False)


def test_ai_gate_blocks_personal_data_reintroduced_after_review():
    with pytest.raises(ValueError, match="weiterhin erkannte"):
        require_reviewed_redacted_text("Write to jane@example.com", confirmed_by_user=True)


def test_ai_gate_accepts_reviewed_clean_text():
    assert require_reviewed_redacted_text("Bitte formuliere meine Berufserfahrung.", confirmed_by_user=True) == "Bitte formuliere meine Berufserfahrung."



def test_local_privacy_endpoint_returns_redacted_text():
    response = client.post("/api/privacy/scan", json={"text": "Mail jane@example.com"})
    assert response.status_code == 200
    payload = response.json()
    assert "jane@example.com" not in payload["redacted_text"]
    assert "[EMAIL_1]" in payload["redacted_text"]
    assert payload["requires_manual_review"] is True


def test_phone_detector_does_not_redact_dates_or_salary_amounts():
    result = redact_personal_data("Startdatum 2026-12-23, Gehalt 100000 CHF")
    assert result["findings"] == []
    assert result["redacted_text"] == "Startdatum 2026-12-23, Gehalt 100000 CHF"


def test_postal_detector_does_not_redact_years_or_currency_codes():
    result = redact_personal_data("Projektjahr 2026, Budget 1000 CHF")
    assert result["findings"] == []
    assert result["redacted_text"] == "Projektjahr 2026, Budget 1000 CHF"
