import pytest

from app.services.ai_orchestrator import estimate_tokens, prepare_ai_prompt


def test_prompt_separates_stable_context_from_retrieved_dynamic_evidence():
    payload = {
        "job": {"title": "Project Manager"},
        "career_master_context": {
            "profile": {"skills": ["Leadership"]},
            "committee": [{"role": "Recruiter"}],
            "rules": [{"key": "truth"}],
            "knowledge": [{"title": "Reference", "content": "Led projects."}],
            "knowledge_selection": {"selected_source_count": 1},
        },
    }
    system, user, full, metrics = prepare_ai_prompt("job_evaluation", "Stable system instructions.", payload)
    assert '"Leadership"' in system
    assert "Led projects." not in system
    assert "Led projects." in user
    assert '"Project Manager"' in user
    assert full == system + "\n" + user
    assert metrics["budget_status"] == "within_budget"
    assert metrics["estimated_input_tokens"] == estimate_tokens(full)


def test_prompt_budget_fails_closed_without_truncating_evidence():
    payload = {
        "job": {"description": "A" * 100_000},
        "career_master_context": {"profile": {"skills": ["Leadership"]}},
    }
    with pytest.raises(ValueError, match="nichts gekürzt"):
        prepare_ai_prompt("job_evaluation", "Instructions", payload)


def test_task_budgets_are_task_specific():
    small = {"career_master_context": {"profile": {"skills": ["Leadership"]}}}
    _, _, _, job_metrics = prepare_ai_prompt("job_evaluation", "Prompt", small)
    _, _, _, cv_metrics = prepare_ai_prompt("cv_optimization", "Prompt", small)
    assert job_metrics["token_budget"] < cv_metrics["token_budget"]


def test_quality_first_model_recommendation_does_not_choose_smallest_model():
    from app.services.ai_orchestrator import recommend_model

    assert recommend_model(["claude-haiku-5", "claude-sonnet-5", "claude-opus-5"], "cv_optimization")["model"] == "claude-opus-5"
    assert recommend_model(["gemini-4-flash", "gemini-4-pro"], "job_evaluation")["model"] == "gemini-4-pro"
    assert recommend_model(["gpt-6-luna", "gpt-6.2-sol"], "cv_optimization")["model"] == "gpt-6.2-sol"


def test_unknown_model_list_fails_to_recommend_a_model():
    from app.services.ai_orchestrator import recommend_model

    result = recommend_model([], "job_evaluation")
    assert result["model"] is None
    assert result["quality_tier"] == "unavailable"



def test_anthropic_cache_minimums_follow_model_documentation():
    from app.services.ai_orchestrator import anthropic_cache_minimum

    assert anthropic_cache_minimum("claude-opus-5-6-20261201") == 512
    assert anthropic_cache_minimum("claude-haiku-4-5") == 4_096
    assert anthropic_cache_minimum("claude-unknown-model") is None
