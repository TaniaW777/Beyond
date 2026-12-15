"""Phase 2B S2 — rate limits, concurrency slots and the shared search budget.

Spec §11.2 (revision 118). Everything here lives in this one process, like the
sessions: a restart resets every counter, slot and the budget. The app must
run with exactly one worker (README, .env.example).

Limiter (§11.2.1)
  * Every limit is an exact rolling window: a request at time t is allowed
    only if fewer than N requests were allowed in (t - W, t]. Allowed requests
    are recorded, rejected ones are not.
  * Storage: per key, one ``array('I')`` of millisecond offsets from the key's
    epoch per limit, never longer than N. The epoch is rebased (in prepare)
    when an offset would exceed 2**31 ms.
  * Two key stores (IP, session), each an ``OrderedDict`` sorted ascending by
    each key's newest recorded timestamp. Only expired keys are removed, and
    only from the front; an unseen key is refused when the store is full of
    active keys.
  * One limiter-wide lock. Each admission: read t inside the lock ->
    evaluate (read-only) -> prepare a complete new snapshot off to the side ->
    create the session (if any) -> commit with ONE attribute assignment.
    Published snapshots are never mutated, so there is nothing to roll back.

Slots (§11.2.2): ``with get_slots().hold(name):`` around exactly one external
call. SearchBudget (§11.2.3): a best-effort rolling 24 h ledger.

The code looks the limiter, the slots and the budget up through the module
getters at call time, so the test fixture can swap them.
"""
from __future__ import annotations

import math
import threading
import time
from array import array
from bisect import bisect_right
from collections import OrderedDict, deque
from contextlib import contextmanager
from typing import Callable, Iterator, Optional

from .errors import ApiError

# --- limits table (§11.2) ----------------------------------------------------

WINDOW_S = 3_600
WINDOW_MS = WINDOW_S * 1000
REBASE_AT_MS = 2 ** 31            # rebase before an offset would exceed this

IP_KEY_CAPACITY = 10_000
SESSION_KEY_CAPACITY = 2_000
MAX_ACTIVE_SESSIONS = 500
SESSION_CAP_RETRY_AFTER_S = 60

# per IP address
IP_LIMITS: dict[str, int] = {
    "general": 600,           # every route except GET /health
    "session_create": 10,     # POST /api/session + POST /api/profile without a session
    "profile": 20,
    "discover": 4,
    "verify": 60,
    "advisor": 60,
}
# per session ID
SESSION_LIMITS: dict[str, int] = {
    "profile": 6,
    "discover": 2,
    "match": 30,
    "report": 30,
    "action_plan": 30,
    "advisor": 30,
}

# endpoint action -> (IP limits, session limits) checked together in group 2
ACTIONS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "session": ((), ()),               # creation adds "session_create" itself
    "profile": (("profile",), ("profile",)),
    "discover": (("discover",), ("discover",)),
    "verify": (("verify",), ()),
    "match": ((), ("match",)),
    "report": ((), ("report",)),
    "action_plan": ((), ("action_plan",)),
    "advisor": (("advisor",), ("advisor",)),
}

_RATE_LIMITED_MSG = "You've reached the limit for this action. Please try again in {n} {unit}."
_TRACKING_FULL_MSG = ("The service is tracking too many clients right now. "
                      "Please try again shortly.")
_SESSIONS_FULL_MSG = ("Beyond has reached its maximum number of active sessions. "
                      "Please try again in a minute.")


# --- clocks ------------------------------------------------------------------

class FakeClock:
    """Deterministic monotonic clock for tests: ``FakeClock(start).advance(s)``.
    It can never move backwards."""

    def __init__(self, start: float = 1_000.0):
        self._t = float(start)

    def __call__(self) -> float:
        return self._t

    def advance(self, seconds: float) -> None:
        if seconds < 0:
            raise ValueError("FakeClock cannot move backwards")
        self._t += seconds


# --- limiter state (immutable once published) ----------------------------------

class KeyState:
    """One key's buffers. Never mutated after it is placed in a published
    store: every admission that touches the key builds a new KeyState."""
    __slots__ = ("epoch_ms", "newest_ms", "bufs")

    def __init__(self, epoch_ms: int, newest_ms: int, bufs: dict[str, array]):
        self.epoch_ms = epoch_ms          # absolute ms; offsets are relative to it
        self.newest_ms = newest_ms        # absolute ms of the newest record, any limit
        self.bufs = bufs                  # limit name -> ascending array('I') offsets

    def window(self, limit: str, cutoff_ms: int) -> tuple[array, int]:
        """(buffer, index of the first entry inside (cutoff, now])."""
        buf = self.bufs.get(limit)
        if buf is None:
            return _EMPTY, 0
        return buf, bisect_right(buf, cutoff_ms - self.epoch_ms)


_EMPTY = array("I")


class LimiterState:
    __slots__ = ("ip_store", "session_store")

    def __init__(self, ip_store: "OrderedDict[str, KeyState]",
                 session_store: "OrderedDict[str, KeyState]"):
        self.ip_store = ip_store
        self.session_store = session_store


class Limiter:
    """Exact rolling-window limiter with snapshot commits (§11.2.1)."""
    __slots__ = ("enabled", "_clock", "_lock", "_state", "ip_capacity",
                 "session_capacity", "max_sessions",
                 "_prepare_hook", "_before_commit_hook")

    def __init__(self, *, clock: Callable[[], float] = time.monotonic,
                 enabled: bool = True, ip_capacity: int = IP_KEY_CAPACITY,
                 session_capacity: int = SESSION_KEY_CAPACITY,
                 max_sessions: int = MAX_ACTIVE_SESSIONS):
        self.enabled = enabled
        self._clock = clock
        self._lock = threading.Lock()
        self._state = LimiterState(OrderedDict(), OrderedDict())
        self.ip_capacity = ip_capacity
        self.session_capacity = session_capacity
        self.max_sessions = max_sessions
        # test-only failure injection points; None in production. The prepare
        # hook runs before every allocation step of the prepare phase (each new
        # buffer and each insertion into a copied store).
        self._prepare_hook: Optional[Callable[[str], None]] = None
        self._before_commit_hook: Optional[Callable[[], None]] = None

    # --- public API ----------------------------------------------------------

    def admit_general(self, ip: str) -> None:
        """Group 1: the general limit on the IP key. Never rolled back."""
        if not self.enabled:
            return
        self._admit(ip_limits=("general",), ip=ip)

    def admit(self, action: str, ip: str, session_id: Optional[str] = None, *,
              create_session: bool = False, sessions=None):
        """Group 2: every limit that applies to the endpoint, all or nothing.
        When ``create_session`` is set, the session is created inside the same
        critical section and returned; otherwise returns None."""
        ip_limits, session_limits = ACTIONS[action]
        if create_session:
            ip_limits = ip_limits + ("session_create",)
        if not self.enabled:
            return sessions.create() if create_session else None
        return self._admit(
            ip_limits=ip_limits, ip=ip,
            session_limits=session_limits if session_id else (),
            session_id=session_id,
            create_session=create_session, sessions=sessions)

    def snapshot(self) -> LimiterState:
        """The current published state (read-only; for tests and status)."""
        return self._state

    # --- admission -------------------------------------------------------------

    def _admit(self, *, ip_limits: tuple[str, ...], ip: str,
               session_limits: tuple[str, ...] = (), session_id: Optional[str] = None,
               create_session: bool = False, sessions=None):
        with self._lock:
            t_ms = math.floor(self._clock() * 1000)     # read once, inside the lock
            cutoff = t_ms - WINDOW_MS
            state = self._state

            # 1. evaluate (read-only) -------------------------------------
            groups = []
            if ip_limits:
                groups.append(("ip", state.ip_store, ip, ip_limits, IP_LIMITS,
                               self.ip_capacity))
            if session_limits:
                groups.append(("session", state.session_store, session_id,
                               session_limits, SESSION_LIMITS, self.session_capacity))
            self._evaluate_limits(groups, t_ms, cutoff)
            for scope, store, key, _limits, _table, capacity in groups:
                self._evaluate_capacity(store, key, capacity, t_ms, cutoff)
            if create_session and sessions.count() >= self.max_sessions:
                raise ApiError(503, "server_at_capacity", _SESSIONS_FULL_MSG,
                               retryable=True, detail={"resource": "sessions"},
                               retry_after_s=SESSION_CAP_RETRY_AFTER_S)

            # 2. prepare a complete new snapshot off to the side -------------
            new_ip = state.ip_store
            new_sess = state.session_store
            for scope, store, key, limits, _table, capacity in groups:
                prepared = self._prepare_store(store, key, limits, capacity,
                                               t_ms, cutoff)
                if scope == "ip":
                    new_ip = prepared
                else:
                    new_sess = prepared
            new_state = LimiterState(new_ip, new_sess)

            # 3. create the session, 4. commit (one assignment) ---------------
            created = None
            try:
                if create_session:
                    created = sessions.create()
                hook = self._before_commit_hook
                if hook is not None:
                    hook()
                self._state = new_state
            except BaseException as e:
                if created is not None:
                    try:
                        sessions.delete(created.id)     # best-effort compensation
                    except BaseException:
                        pass                            # orphan expires after the TTL
                if isinstance(e, Exception):
                    raise ApiError(500, "internal_error",
                                   "The request could not be completed. Please try again.",
                                   retryable=True) from e
                raise
            return created

    def _evaluate_limits(self, groups, t_ms: int, cutoff: int) -> None:
        worst: Optional[tuple[int, str, str]] = None
        for scope, store, key, limits, table, _cap in groups:
            ks = store.get(key)
            if ks is None:
                continue
            for name in limits:
                n = table[name]
                buf, start = ks.window(name, cutoff)
                in_window = len(buf) - start
                if in_window >= n:
                    # the entry that must leave before one more fits
                    oldest = buf[len(buf) - n] + ks.epoch_ms
                    retry = max(1, math.ceil((oldest + WINDOW_MS - t_ms) / 1000))
                    if worst is None or retry > worst[0]:
                        worst = (retry, scope, name)
        if worst is not None:
            retry, scope, name = worst
            minutes = max(1, math.ceil(retry / 60))
            raise ApiError(
                429, "rate_limited",
                _RATE_LIMITED_MSG.format(n=minutes, unit="minute" if minutes == 1 else "minutes"),
                retryable=True, detail={"limit": name, "scope": scope},
                retry_after_s=retry)

    @staticmethod
    def _front_expired(store, key, cutoff: int) -> int:
        """How many keys of the leading expired run would cleanup remove (the
        touched key is excluded: it moves to the end instead)."""
        n = 0
        for k, ks in store.items():
            if ks.newest_ms > cutoff:
                break
            if k != key:
                n += 1
        return n

    def _evaluate_capacity(self, store, key, capacity: int, t_ms: int,
                           cutoff: int) -> None:
        if key in store or len(store) < capacity:
            return
        if len(store) + 1 - self._front_expired(store, key, cutoff) <= capacity:
            return
        front = next((ks for ks in store.values() if ks.newest_ms > cutoff), None)
        wait_ms = (front.newest_ms + WINDOW_MS - t_ms) if front else 1000
        raise ApiError(503, "server_at_capacity", _TRACKING_FULL_MSG,
                       retryable=True, detail={"resource": "rate_limit_tracking"},
                       retry_after_s=max(1, math.ceil(wait_ms / 1000)))

    def _prepare_store(self, store, key, limits, capacity: int, t_ms: int,
                       cutoff: int) -> "OrderedDict[str, KeyState]":
        new_ks = self._prepare_key(store.get(key), limits, t_ms, cutoff)
        copy = store.copy()                                  # keeps the order
        unseen = key not in copy
        self._insert(copy, key, new_ks)
        copy.move_to_end(key)
        if unseen and len(store) >= capacity:
            # cleanup: pop expired keys only from the front, only while expired
            while copy:
                k, ks = next(iter(copy.items()))
                if ks.newest_ms > cutoff:
                    break
                copy.popitem(last=False)
        if len(copy) > capacity:          # cannot happen: evaluate checked it
            raise AssertionError("limiter key store over capacity")
        return copy

    def _step(self, what: str) -> None:
        hook = self._prepare_hook
        if hook is not None:
            hook(what)

    def _insert(self, copy, key, value) -> None:
        self._step("insert")
        copy[key] = value

    def _prepare_key(self, ks: Optional[KeyState], limits, t_ms: int,
                     cutoff: int) -> KeyState:
        if ks is None:
            bufs = {}
            for name in limits:
                self._step("buffer")
                bufs[name] = array("I", [0])
            return KeyState(t_ms, t_ms, bufs)
        epoch = ks.epoch_ms
        new_epoch = epoch
        if t_ms - epoch >= REBASE_AT_MS:
            new_epoch = cutoff                 # every pruned entry is later than this
        shift = epoch - new_epoch
        bufs: dict[str, array] = {}
        for name, buf in ks.bufs.items():
            self._step("buffer")
            start = bisect_right(buf, cutoff - epoch)
            kept = buf[start:]
            if shift:
                kept = array("I", (o + shift for o in kept))
            if name in limits:
                kept.append(t_ms - new_epoch)
            if kept:
                bufs[name] = kept
        for name in limits:
            if name not in bufs:
                self._step("buffer")
                bufs[name] = array("I", [t_ms - new_epoch])
        return KeyState(new_epoch, t_ms, bufs)


# --- concurrency slots (§11.2.2) ------------------------------------------------

class SlotBusyError(Exception):
    """A concurrency slot wasn't available within its wait. Not a quota error."""
    slot = ""
    retry_after_s = 15

    def __init__(self, message: str = ""):
        super().__init__(message or f"{self.slot} slot busy")


class LLMBusyError(SlotBusyError):
    slot = "llm"
    retry_after_s = 15


class SearchSlotBusyError(SlotBusyError):
    slot = "search"
    retry_after_s = 30


class VerifyBusyError(SlotBusyError):
    slot = "verify"
    retry_after_s = 15


SLOT_CAPACITY = {"search": 1, "llm": 3, "verify": 2}
SLOT_WAIT_S = {"search": 10.0, "llm": 10.0, "verify": 2.0}
_SLOT_ERRORS = {"search": SearchSlotBusyError, "llm": LLMBusyError,
                "verify": VerifyBusyError}


class _Slot:
    """One slot type: a ``threading.BoundedSemaphore`` for the capacity, plus
    a FIFO queue of waiters so a thread that just released can't barge ahead
    of one already waiting (two discovery runs interleave their searches).
    The wait is measured from the start of this acquisition only."""

    def __init__(self, capacity: int):
        self.sem = threading.BoundedSemaphore(capacity)
        self._cond = threading.Condition()
        self._queue: deque[object] = deque()

    def acquire(self, timeout: float) -> bool:
        deadline = time.monotonic() + max(0.0, timeout)
        me = object()
        with self._cond:
            self._queue.append(me)
            self._cond.notify_all()
            try:
                while not (self._queue[0] is me and self.sem.acquire(blocking=False)):
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        return False
                    self._cond.wait(remaining)
                return True
            finally:
                self._queue.remove(me)
                self._cond.notify_all()

    def release(self) -> None:
        with self._cond:
            self.sem.release()
            self._cond.notify_all()


class Slots:
    """Concurrency slots, acquired only via ``with slots.hold(name):``. Order:
    verify before llm; search on its own. A timed-out acquisition holds
    nothing; a held slot is released on every exit (BaseException included)."""

    def __init__(self, capacity: Optional[dict[str, int]] = None,
                 wait_s: Optional[dict[str, float]] = None):
        self.capacity = dict(SLOT_CAPACITY, **(capacity or {}))
        self.wait_s = dict(SLOT_WAIT_S, **(wait_s or {}))
        self._slots = {name: _Slot(n) for name, n in self.capacity.items()}

    @contextmanager
    def hold(self, name: str, wait_s: Optional[float] = None) -> Iterator[None]:
        slot = self._slots[name]
        wait = self.wait_s[name] if wait_s is None else wait_s
        if not slot.acquire(wait):
            raise _SLOT_ERRORS[name]()
        try:
            yield
        finally:
            slot.release()

    def free(self, name: str) -> int:
        """Currently free places (diagnostics and tests)."""
        return self._slots[name].sem._value


# --- shared search budget (§11.2.3) ---------------------------------------------

SEARCH_BUDGET_WINDOW_S = 86_400
SEARCH_BUDGET_THRESHOLD = 12_000


class SearchBudget:
    """Best-effort usage guard: a rolling 24 h ledger of search tokens. Not a
    spending cap (it resets on restart and counts only search tokens)."""

    def __init__(self, total: int = 200_000, *,
                 clock: Callable[[], float] = time.monotonic,
                 window_s: float = SEARCH_BUDGET_WINDOW_S):
        self.total = total
        self._clock = clock
        self._window = window_s
        self._lock = threading.Lock()
        self._ledger: deque[tuple[float, int]] = deque()
        self._sum = 0

    def _prune_locked(self, now: float) -> None:
        while self._ledger and self._ledger[0][0] <= now - self._window:
            self._sum -= self._ledger.popleft()[1]

    def record(self, tokens: int) -> None:
        if tokens <= 0:
            return
        with self._lock:
            now = self._clock()
            self._prune_locked(now)
            self._ledger.append((now, int(tokens)))
            self._sum += int(tokens)

    def spent(self) -> int:
        with self._lock:
            self._prune_locked(self._clock())
            return self._sum

    def set_spent(self, tokens: int) -> None:
        """Replace the ledger with one entry (tests assign tokens_spent)."""
        with self._lock:
            self._ledger.clear()
            self._sum = 0
            if tokens > 0:
                self._ledger.append((self._clock(), int(tokens)))
                self._sum = int(tokens)

    def remaining(self) -> int:
        return max(0, self.total - self.spent())

    def threshold(self) -> int:
        return min(SEARCH_BUDGET_THRESHOLD, self.total)

    def exhausted(self) -> bool:
        """The discovery pre-check: too little left to start a search."""
        return self.remaining() < self.threshold()


# --- client address (§11.2.4) ---------------------------------------------------

def client_ip(request, trusted_hops: int = 0) -> str:
    """``request.client.host``, or with ``trusted_hops`` = N > 0 the N-th
    address from the right of X-Forwarded-For (falls back to the peer address
    when the header has fewer entries)."""
    peer = request.client.host if request.client else "unknown"
    if trusted_hops <= 0:
        return peer
    raw = ",".join(request.headers.getlist("x-forwarded-for"))
    entries = [e.strip() for e in raw.split(",") if e.strip()]
    if len(entries) < trusted_hops:
        return peer
    return entries[-trusted_hops]


class GroqCallBudget:
    """Thread-safe atomic counter limiting total outgoing Groq HTTP requests.

    When ``max_calls`` is None (default outside budgeted runs), calls are tracked
    without blocking. When configured to an integer >= 0, ``reserve_slot()`` /
    ``reserve()`` denies any attempt that would exceed ``max_calls`` before an
    HTTP call is made. Each accepted reservation receives a unique monotonic
    ``seq`` ID so rollback removes only the caller's own reservation.
    """

    def __init__(self, max_calls: Optional[int] = None):
        self.max_calls = max(0, int(max_calls)) if max_calls is not None else None
        self._lock = threading.Lock()
        self._calls = 0
        self._rejected = 0
        self._next_seq = 0
        self._ledger: list[dict[str, str | int]] = []

    def reserve_slot(self, channel: str = "groq", model: str = "") -> Optional[int]:
        """Atomically reserve one call slot and return its unique reservation ID, or None."""
        with self._lock:
            if self.max_calls is not None and self._calls >= self.max_calls:
                self._rejected += 1
                return None
            self._next_seq += 1
            seq = self._next_seq
            self._calls += 1
            self._ledger.append({
                "seq": seq,
                "channel": str(channel),
                "model": str(model),
            })
            return seq

    def reserve(self, channel: str = "groq", model: str = "") -> bool:
        return self.reserve_slot(channel, model) is not None

    def release_slot(self, reservation_id: int, *, count_as_rejected: bool = True) -> bool:
        """Roll back only the exact reservation identified by ``reservation_id``."""
        with self._lock:
            for idx in range(len(self._ledger) - 1, -1, -1):
                if self._ledger[idx]["seq"] == reservation_id:
                    del self._ledger[idx]
                    if self._calls > 0:
                        self._calls -= 1
                    if count_as_rejected:
                        self._rejected += 1
                    return True
            return False

    def record_rejected(self) -> None:
        """Record a call rejected by an external ceiling before reserving a slot."""
        with self._lock:
            self._rejected += 1

    def spent(self) -> int:
        with self._lock:
            return self._calls

    def rejected(self) -> int:
        with self._lock:
            return self._rejected

    def remaining(self) -> Optional[int]:
        with self._lock:
            if self.max_calls is None:
                return None
            return max(0, self.max_calls - self._calls)

    def ledger(self) -> list[dict[str, str | int]]:
        with self._lock:
            return [dict(entry) for entry in self._ledger]


# --- process-wide instances and getters (looked up at call time) -----------------

_limiter = Limiter(enabled=True)
_slots = Slots()
_search_budget = SearchBudget()
_groq_call_budget = GroqCallBudget()


def get_limiter() -> Limiter:
    return _limiter


def get_slots() -> Slots:
    return _slots


def get_search_budget() -> SearchBudget:
    return _search_budget


def get_groq_call_budget() -> GroqCallBudget:
    return _groq_call_budget


def configure_search_budget(total: int) -> None:
    """Called once by main.py with DISCOVERY_TOKEN_BUDGET."""
    global _search_budget
    _search_budget = SearchBudget(total)


def configure_groq_call_budget(max_calls: Optional[int] = None) -> GroqCallBudget:
    """Configure the process-lifetime outgoing Groq HTTP request budget at startup."""
    global _groq_call_budget
    _groq_call_budget = GroqCallBudget(max_calls)
    return _groq_call_budget


def status() -> dict:
    """The safe /api/status block (nothing secret)."""
    return {
        "enabled": get_limiter().enabled,
        "window_s": WINDOW_S,
        "limits": {"per_ip": dict(IP_LIMITS), "per_session": dict(SESSION_LIMITS),
                   "max_active_sessions": MAX_ACTIVE_SESSIONS},
        "slots": dict(get_slots().capacity),
        "search_budget_remaining": get_search_budget().remaining(),
    }
