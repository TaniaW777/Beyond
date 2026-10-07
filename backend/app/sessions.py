"""Session-only storage. No accounts, no persistence, no database.

Everything a user tells Beyond lives in an in-memory store with a TTL and is
dropped when the session expires or the process stops. We never claim deletion
the implementation doesn't guarantee: the guarantee here is exactly "memory +
TTL + process lifetime, nothing else".
"""
from __future__ import annotations

import secrets
import threading
import time
from typing import Any, Optional

from .schemas import Profile, utcnow


class Session:
    __slots__ = ("id", "created_at", "expires_at", "data")

    def __init__(self, session_id: str, ttl_seconds: int):
        self.id = session_id
        self.created_at = time.monotonic()
        self.expires_at = self.created_at + ttl_seconds
        self.data: dict[str, Any] = {"profile": None, "chat": [], "opportunities": []}

    @property
    def profile(self) -> Optional[Profile]:
        return self.data.get("profile")

    def expired(self) -> bool:
        return time.monotonic() >= self.expires_at


class SessionStore:
    def __init__(self, ttl_seconds: int = 3600):
        self._ttl = ttl_seconds
        self._sessions: dict[str, Session] = {}
        self._lock = threading.Lock()

    def create(self) -> Session:
        sid = secrets.token_urlsafe(24)
        with self._lock:
            self._sweep_locked()
            self._sessions[sid] = Session(sid, self._ttl)
        return self._sessions[sid]

    def get(self, session_id: str) -> Optional[Session]:
        with self._lock:
            s = self._sessions.get(session_id)
            if s is None:
                return None
            if s.expired():
                del self._sessions[session_id]
                return None
            return s

    def delete(self, session_id: str) -> bool:
        with self._lock:
            return self._sessions.pop(session_id, None) is not None

    def _sweep_locked(self) -> None:
        for sid in [sid for sid, s in self._sessions.items() if s.expired()]:
            del self._sessions[sid]

    def sweep(self) -> None:
        with self._lock:
            self._sweep_locked()

    def count(self) -> int:
        with self._lock:
            self._sweep_locked()
            return len(self._sessions)
