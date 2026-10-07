import time

from backend.app.sessions import SessionStore


def test_create_get_roundtrip():
    store = SessionStore(ttl_seconds=60)
    s = store.create()
    assert store.get(s.id) is not None
    assert store.get(s.id).data["profile"] is None


def test_expired_session_is_gone():
    store = SessionStore(ttl_seconds=1)
    s = store.create()
    # force expiry
    store.get(s.id).expires_at = time.monotonic() - 1
    assert store.get(s.id) is None
    assert store.count() == 0


def test_delete():
    store = SessionStore(ttl_seconds=60)
    s = store.create()
    assert store.delete(s.id) is True
    assert store.delete(s.id) is False
    assert store.get(s.id) is None


def test_unknown_session():
    assert SessionStore().get("nope") is None
