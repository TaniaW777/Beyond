"""Session-only storage. No accounts, no persistence, no database.

Everything a user tells Beyond lives in an in-memory store with a TTL and is
dropped when the session expires or the process stops. We never claim deletion
the implementation doesn't guarantee: the guarantee here is exactly "memory +
TTL + process lifetime, nothing else".

Phase 2B B2 (spec rev 118 §6.1–6.2):
  * Rolling expiry: every valid request that names a session refreshes it
    (``get(..., touch=True)``); a session expires after ``ttl`` seconds without
    activity. A session with work in progress (``active_ops > 0``) never expires.
  * Leases: every expensive endpoint runs inside ``store.lease(session, op)``.
    One expensive operation per session at a time (``op_running``; a second one
    gets 409 operation_in_progress). The work runs outside the session lock;
    its result is written only through ``Lease.commit``, which checks that the
    session still exists (409 session_ended) and that its generation hasn't
    moved since the lease started (409 stale_generation).
  * Generations: a successful profile submission (and, from B5, the start of a
    discovery run) moves ``generation`` forward and clears the later results.

Lock order: limiter lock -> SessionStore._lock, and Session.lock ->
SessionStore._lock. Nothing holds SessionStore._lock while taking either.
"""
from __future__ import annotations

import secrets
import threading
import time
from contextlib import contextmanager
from typing import Any, Callable, Iterator, Optional

from .errors import ApiError
from .schemas import Profile, utcnow

# R1 (user decision 2026-11-08): the last complete, successful result set is
# kept under LAST_GOOD_KEY. A new generation never clears it, so a failed,
# rate-limited or interrupted rerun can restore it (main.py restore_results).
LAST_GOOD_KEY = "last_good"
RESULT_KEYS = ("profile", "profile_analysis", "candidates", "selected_ids",
               "unchecked_without_url", "discovery", "verified", "verification_failures",
               "verify_requests", "matches", "report", "action_plan", "chat")

# results that depend on the current profile (cleared on a new generation)
DOWNSTREAM_KEYS = ("candidates", "selected_ids", "unchecked_without_url", "discovery",
                   "verified", "verification_failures", "verify_requests", "matches",
                   "report", "action_plan")


class Session:
    __slots__ = ("id", "created_at", "expires_at", "data", "ttl", "last_active",
                 "active_ops", "generation", "lock", "op_running")

    def __init__(self, session_id: str, ttl_seconds: int):
        self.id = session_id
        self.ttl = ttl_seconds
        self.created_at = time.monotonic()
        self.last_active = self.created_at
        self.expires_at = self.created_at + ttl_seconds   # refreshed by touch()
        self.data: dict[str, Any] = {"profile": None, "chat": [], "opportunities": []}
        self.active_ops = 0
        self.generation = 0
        self.lock = threading.Lock()
        self.op_running: Optional[str] = None

    @property
    def profile(self) -> Optional[Profile]:
        return self.data.get("profile")

    def touch(self) -> None:
        self.last_active = time.monotonic()
        self.expires_at = self.last_active + self.ttl

    def expired(self) -> bool:
        return self.active_ops == 0 and time.monotonic() >= self.expires_at

    def expires_in_s(self) -> int:
        return max(0, int(self.expires_at - time.monotonic()))

    def clear_downstream(self) -> None:
        """Drop every result built on the previous generation (§6.2)."""
        for key in DOWNSTREAM_KEYS:
            self.data.pop(key, None)
        self.data["chat"] = []


def _session_ended() -> ApiError:
    return ApiError(409, "session_ended",
                    "This session has ended. Please start again.",
                    retryable=False)


def stale_generation(current: int) -> ApiError:
    return ApiError(409, "stale_generation",
                    "Your inputs changed while this was running. Reload your "
                    "results and try again.",
                    retryable=False, detail={"current_generation": current})


class Lease:
    """One expensive operation on one session (see the module docstring)."""

    def __init__(self, store: "SessionStore", session: Session, op: str):
        self.store = store
        self.session = session
        self.op = op
        self.gen_at_start = session.generation
        self.committed = False

    def commit(self, write: Callable[[], None], *, new_generation: bool = False) -> None:
        """Apply ``write`` under the session lock, only if the session is still
        the live one and (unless this operation creates the next generation)
        its generation is unchanged. ``new_generation`` moves the generation
        forward and clears later results before ``write`` runs."""
        s = self.session
        with s.lock:
            if not self.store.is_current(s):
                raise _session_ended()
            if not new_generation and s.generation != self.gen_at_start:
                raise stale_generation(s.generation)
            if new_generation:
                s.generation += 1
                s.clear_downstream()
            write()
            self.committed = True

    def start_generation(self) -> None:
        """Move to the next generation now and clear later results (used when
        a discovery run starts, §7.1). Later commits in this lease check
        against the new generation."""
        self.commit(lambda: None, new_generation=True)
        self.gen_at_start = self.session.generation


class SessionStore:
    def __init__(self, ttl_seconds: int = 3600):
        self._ttl = ttl_seconds
        self._sessions: dict[str, Session] = {}
        self._lock = threading.Lock()

    @property
    def ttl_seconds(self) -> int:
        return self._ttl

    def create(self) -> Session:
        sid = secrets.token_urlsafe(24)
        with self._lock:
            self._sweep_locked()
            self._sessions[sid] = Session(sid, self._ttl)
        return self._sessions[sid]

    def get(self, session_id: str, *, touch: bool = True) -> Optional[Session]:
        """The live session, or None. ``touch`` (the default) counts the
        request as activity and extends the rolling expiry."""
        with self._lock:
            s = self._sessions.get(session_id)
            if s is None:
                return None
            if s.expired():
                del self._sessions[session_id]
                return None
            if touch:
                s.touch()
            return s

    def is_current(self, session: Session) -> bool:
        """True while ``session`` is still the object stored under its ID."""
        with self._lock:
            return self._sessions.get(session.id) is session

    def delete(self, session_id: str) -> bool:
        with self._lock:
            return self._sessions.pop(session_id, None) is not None

    @contextmanager
    def lease(self, session: Session, op: str, *,
              generation: Optional[int] = None) -> Iterator[Lease]:
        """Hold ``session`` for one expensive operation. ``generation``, when
        the client sent one, must match the current generation (409
        stale_generation otherwise)."""
        with session.lock:
            if session.op_running is not None:
                raise ApiError(409, "operation_in_progress",
                               "This session is busy in another tab. Please wait "
                               "for it to finish.",
                               retryable=True, detail={"op_running": session.op_running})
            if generation is not None and generation != session.generation:
                raise stale_generation(session.generation)
            session.op_running = op
            session.active_ops += 1
        try:
            yield Lease(self, session, op)
        finally:
            with session.lock:
                session.active_ops -= 1
                session.op_running = None
                session.touch()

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
