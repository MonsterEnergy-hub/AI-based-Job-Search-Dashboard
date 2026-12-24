from app.services.ai_pricing import PRICING_VERSION, estimate_provider_cost


def test_anthropic_cost_uses_input_output_cache_read_and_cache_write_rates():
    cost, version = estimate_provider_cost(
        "anthropic",
        "claude-sonnet-5-6-20261201",
        {
            "input_tokens": 1_000,
            "output_tokens": 100,
            "cached_input_tokens": 500,
            "cache_write_tokens": 200,
        },
    )
    assert cost == 0.00355
    assert version == PRICING_VERSION


def test_unknown_models_and_providers_never_receive_guessed_prices():
    usage = {"input_tokens": 1000, "output_tokens": 100, "cached_input_tokens": 0, "cache_write_tokens": 0}
    assert estimate_provider_cost("anthropic", "claude-future-9", usage) == (None, None)
    assert estimate_provider_cost("openai", "gpt-6.2-sol", usage) == (None, None)
    assert estimate_provider_cost("gemini", "gemini-4-neon", usage) == (None, None)
