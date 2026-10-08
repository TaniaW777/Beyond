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
