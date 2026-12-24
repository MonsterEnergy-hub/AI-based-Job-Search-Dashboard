from app.services.ai_usage import normalize_usage


def test_openai_usage_is_normalized_without_storing_prompt_content():
    usage = normalize_usage("openai", {
        "usage": {
            "prompt_tokens": 1200,
            "completion_tokens": 250,
            "prompt_tokens_details": {"cached_tokens": 700, "cache_write_tokens": 100},
        }
    }, "private prompt text", 345)
    assert usage == {
        "input_tokens": 1200,
        "output_tokens": 250,
        "cached_input_tokens": 700,
        "cache_write_tokens": 100,
        "estimated_input_tokens": None,
        "duration_ms": 345,
        "usage_source": "provider",
    }


def test_missing_provider_usage_uses_labeled_input_estimate():
    usage = normalize_usage("gemini", {}, "12345678", 10)
    assert usage["input_tokens"] is None
    assert usage["output_tokens"] is None
    assert usage["estimated_input_tokens"] == 2
    assert usage["usage_source"] == "estimated"


def test_anthropic_cache_read_tokens_are_reported():
    usage = normalize_usage("anthropic", {
        "usage": {
            "input_tokens": 800,
            "output_tokens": 120,
            "cache_read_input_tokens": 500,
        }
    }, "prompt", 20)
    assert usage["input_tokens"] == 800
    assert usage["output_tokens"] == 120
    assert usage["cached_input_tokens"] == 500
    assert usage["usage_source"] == "provider"


def test_gemini_usage_metadata_is_supported():
    usage = normalize_usage("gemini", {
        "usageMetadata": {
            "promptTokenCount": 900,
            "candidatesTokenCount": 100,
            "cachedContentTokenCount": 600,
        }
    }, "prompt", 20)
    assert usage["input_tokens"] == 900
    assert usage["output_tokens"] == 100
    assert usage["cached_input_tokens"] == 600



def test_anthropic_cache_creation_tokens_are_separate_from_cache_reads():
    usage = normalize_usage("anthropic", {
        "usage": {
            "input_tokens": 500,
            "output_tokens": 100,
            "cache_read_input_tokens": 300,
            "cache_creation_input_tokens": 700,
        }
    }, "prompt", 20)
    assert usage["cached_input_tokens"] == 300
    assert usage["cache_write_tokens"] == 700


def test_gemini_cache_write_tokens_are_optional_and_safe():
    usage = normalize_usage("gemini", {
        "usageMetadata": {
            "promptTokenCount": 900,
            "candidatesTokenCount": 100,
            "cachedContentTokenCount": 600,
            "cacheWriteTokenCount": 50,
        }
    }, "prompt", 20)
    assert usage["cached_input_tokens"] == 600
    assert usage["cache_write_tokens"] == 50
