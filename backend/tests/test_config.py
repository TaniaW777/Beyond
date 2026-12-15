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
    monkeypatch.delenv("GROQ_CALL_BUDGET", raising=False)
    s = load_settings()
    s.validate()  # should not raise
    assert s.llm_chain[0].startswith("groq:")
    assert s.groq_call_budget is None


def test_groq_call_budget_parsing_and_validation(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key")

    monkeypatch.setenv("GROQ_CALL_BUDGET", "30")
    s30 = load_settings()
    s30.validate()
    assert s30.groq_call_budget == 30

    monkeypatch.setenv("GROQ_CALL_BUDGET", "0")
    s0 = load_settings()
    s0.validate()
    assert s0.groq_call_budget == 0

    monkeypatch.setenv("GROQ_CALL_BUDGET", "  ")
    s_blank = load_settings()
    s_blank.validate()
    assert s_blank.groq_call_budget is None

    for raw in ("-1", "abc", "3.5"):
        monkeypatch.setenv("GROQ_CALL_BUDGET", raw)
        bad = load_settings()
        with pytest.raises(ConfigError, match="GROQ_CALL_BUDGET"):
            bad.validate()

    with pytest.raises(ConfigError, match="GROQ_CALL_BUDGET"):
        Settings(groq_api_key="x", groq_call_budget=True).validate()
    with pytest.raises(ConfigError, match="GROQ_CALL_BUDGET"):
        Settings(groq_api_key="x", groq_call_budget=-5).validate()
