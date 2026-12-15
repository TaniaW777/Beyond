import os
import pytest

os.environ.setdefault("GROQ_API_KEY", "test-key-only")  # never a real key

from fastapi.testclient import TestClient  # noqa: E402

from backend.app.main import app  # noqa: E402


@pytest.fixture()
def client():
    return TestClient(app)


@pytest.fixture(autouse=True)
def _no_real_sleep(monkeypatch):
    """Test infra: retry backoff must not make the suite wait. Chains built
    during a test pick up this patched sleep at construction time."""
    monkeypatch.setattr("time.sleep", lambda s: None)


@pytest.fixture(autouse=True)
def _s2_limits_isolation(monkeypatch):
    """Phase 2B S2 (spec 11.2.6): existing tests run without rate limits.
    Installs a disabled limiter, fresh slots and a fresh search budget; the app
    looks all three up through getters at call time. Tests of the real limiter
    build their own (tests/test_limits*.py, tests/test_slots.py)."""
    from backend.app import limits
    import backend.app.main as m
    monkeypatch.setattr(limits, "_limiter", limits.Limiter(enabled=False))
    monkeypatch.setattr(limits, "_slots", limits.Slots())
    monkeypatch.setattr(limits, "_search_budget",
                        limits.SearchBudget(m.settings.discovery_token_budget))
    monkeypatch.setattr(limits, "_groq_call_budget", limits.GroqCallBudget(None))
