from app.services.job_evaluation import _provider_request


def _payload():
    return {
        "job": {"title": "Einzigartige Zielposition 7f91", "description": "Dynamische Stellenbeschreibung."},
        "career_master_context": {
            "profile": {"professional_summary": "Berufliches Profil " + ("Leadership Projektmanagement " * 180)},
            "ikigai": {"strengths": ["Moderation"]},
            "likert_preferences": [{"criterion": "Autonomie", "score": 5}],
            "committee": [{"role": "Recruiter"}],
            "rules": [{"key": "truth"}],
            "privacy": {"personal_identifiers_included": False},
            "knowledge": [{"title": "Zeugnis", "content": "Belegstelle aus dem Arbeitszeugnis."}],
            "knowledge_selection": {"selected_source_count": 1},
        },
    }


def test_openai_request_keeps_stable_prefix_separate_from_job_specific_data():
    _, _, body = _provider_request("openai", "gpt-test", "test-key", _payload())
    system = body["messages"][0]["content"]
    user = body["messages"][1]["content"]
    assert "Berufliches Profil" in system
    assert "Einzigartige Zielposition 7f91" not in system
    assert "Einzigartige Zielposition 7f91" in user
    assert "Belegstelle aus dem Arbeitszeugnis." in user


def test_anthropic_request_marks_large_stable_prefix_for_prompt_cache():
    _, _, body = _provider_request("anthropic", "claude-opus-5-6", "test-key", _payload())
    assert isinstance(body["system"], list)
    assert body["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert "Einzigartige Zielposition 7f91" not in body["system"][0]["text"]


def test_gemini_request_keeps_stable_context_in_system_instruction():
    _, _, body = _provider_request("gemini", "gemini-test", "test-key", _payload())
    system = body["systemInstruction"]["parts"][0]["text"]
    user = body["contents"][0]["parts"][0]["text"]
    assert "Berufliches Profil" in system
    assert "Einzigartige Zielposition 7f91" not in system
    assert "Einzigartige Zielposition 7f91" in user



def test_unknown_anthropic_model_does_not_receive_unverified_cache_marker():
    _, _, body = _provider_request("anthropic", "claude-custom-model", "test-key", _payload())
    assert isinstance(body["system"], str)
