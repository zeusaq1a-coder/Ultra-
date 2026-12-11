import json

from ai_hub.config import Settings


def test_supported_providers_are_explicit():
    from ai_hub.providers import PROVIDERS

    assert PROVIDERS == ("openai", "claude", "gemini", "deepseek", "groq", "mistral", "openrouter")


def test_named_accounts_are_loaded_without_losing_aliases(monkeypatch):
    monkeypatch.setenv(
        "AI_HUB_ACCOUNTS_JSON",
        json.dumps({
            "claude_personal": {
                "provider": "claude",
                "model": "anthropic/example-model",
                "api_key": "test-secret",
            },
            "gemini_research": {
                "provider": "gemini",
                "model": "gemini/example-model",
                "api_key": "another-test-secret",
            },
        }),
    )
    accounts = Settings.from_env().accounts()
    assert set(accounts) == {"claude_personal", "gemini_research"}
    assert accounts["claude_personal"].provider == "claude"
    assert accounts["gemini_research"].model == "gemini/example-model"


def test_invalid_accounts_json_is_reported(monkeypatch):
    monkeypatch.setenv("AI_HUB_ACCOUNTS_JSON", "{not-json}")
    try:
        Settings.from_env().accounts()
    except ValueError as exc:
        assert "valid JSON" in str(exc)
    else:
        raise AssertionError("Invalid JSON should fail explicitly")


def test_account_listing_never_returns_api_keys(monkeypatch):
    from ai_hub.config import Account
    from ai_hub.providers import available_accounts
    import ai_hub.providers as providers

    monkeypatch.setattr(
        providers,
        "_accounts",
        lambda: {
            "claude_personal": Account(
                "claude_personal", "claude", "anthropic/example-model", "secret-test-value"
            )
        },
    )
    listed = available_accounts()
    assert listed == [{"account": "claude_personal", "provider": "claude", "model": "anthropic/example-model"}]
    assert "secret-test-value" not in repr(listed)
