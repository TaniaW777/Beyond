import pytest

from backend.app.config import ConfigError, Settings, load_settings


def test_settings_reject_missing_groq_key():
    s = Settings(groq_api_key="")
    with pytest.raises(ConfigError, match="GROQ_API_KEY"):
        s.validate()


def test_settings_reject_bad_chain_entries():
    s = Settings(groq_api_key="x", llm_chain=["no-model"])
    with pytest.raises(ConfigError, match="no-model"):
        s.validate()


def test_settings_reject_nonpositive_ttl_and_budget():
    s = Settings(groq_api_key="x", session_ttl_seconds=0)
    with pytest.raises(ConfigError, match="SESSION_TTL"):
        s.validate()
    s2 = Settings(groq_api_key="x", discovery_token_budget=-1)
    with pytest.raises(ConfigError, match="DISCOVERY_TOKEN_BUDGET"):
        s2.validate()


def test_defaults_valid(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    s = load_settings()
    s.validate()  # should not raise
    assert s.llm_chain[0].startswith("groq:")
