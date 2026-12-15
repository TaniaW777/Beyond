"""Phase 2B S2 — exact rolling-window limiter, key stores, snapshot commits,
search budget and client address (spec §11.2.1, §11.2.3, §11.2.4).

All limiter tests use an injected FakeClock or a deterministic stepping clock;
none of them waits for real time."""
import math
import random
import threading
import time
import tracemalloc
from array import array
from collections import OrderedDict

import pytest

from backend.app import limits as L
from backend.app.config import Settings
from backend.app.errors import ApiError
from backend.app.limits import (FakeClock, KeyState, Limiter, LimiterState,
                                SearchBudget, client_ip)

T0 = 1_000.0
W = L.WINDOW_S


# --- helpers -----------------------------------------------------------------

def _store_snap(store):
    return [(k, ks.epoch_ms, ks.newest_ms,
             {n: list(b) for n, b in ks.bufs.items()}) for k, ks in store.items()]


def snap(lim):
    st = lim._state
    return (_store_snap(st.ip_store), _store_snap(st.session_store))


def refused(fn, status=429):
    with pytest.raises(ApiError) as e:
        fn()
    assert e.value.status == status
    return e.value


def in_window(lim, scope, key, limit):
    st = lim._state
    store = st.ip_store if scope == "ip" else st.session_store
    ks = store.get(key)
    if ks is None:
        return 0
    t_ms = math.floor(lim._clock() * 1000)
    buf, start = ks.window(limit, t_ms - L.WINDOW_MS)
    return len(buf) - start


def assert_sorted_by_newest(store):
    newest = [ks.newest_ms for ks in store.values()]
    assert newest == sorted(newest)
    for ks in store.values():
        mx = max(max(b) for b in ks.bufs.values()) + ks.epoch_ms
        assert ks.newest_ms == mx            # newest across all of the key's limits


class SteppingClock:
    """Monotonic clock that advances a fixed step on every read (one read per
    admission, inside the limiter lock)."""

    def __init__(self, start=T0, step=1.0):
        self.t = start
        self.step = step

    def __call__(self):
        self.t += self.step
        return self.t


# --- window -------------------------------------------------------------------

def test_allowed_at_limit_refused_after():
    clock = FakeClock(T0)
    lim = Limiter(clock=clock)
    for _ in range(4):                       # discover: 4 per hour per IP
        lim.admit("discover", "1.1.1.1")
        clock.advance(1)
    err = refused(lambda: lim.admit("discover", "1.1.1.1"))
    assert err.code == "rate_limited" and err.retryable
    assert err.detail == {"limit": "discover", "scope": "ip"}


def test_allowed_again_when_oldest_expires():
    clock = FakeClock(T0)
    lim = Limiter(clock=clock)
    for i in range(4):
        lim.admit("discover", "ip")
        clock.advance(10)
    # now T0+40; the oldest (T0) leaves the half-open window at exactly T0+W
    clock.advance(W - 40 - 0.001)
    refused(lambda: lim.admit("discover", "ip"))
    clock.advance(0.001)
    lim.admit("discover", "ip")              # (t - W, t] no longer contains T0
    refused(lambda: lim.admit("discover", "ip"))
    clock.advance(10)                        # second-oldest (T0+10) leaves
    lim.admit("discover", "ip")


def test_never_more_than_n_in_any_rolling_window_randomized():
    rng = random.Random(1234)
    clock = FakeClock(T0)
    lim = Limiter(clock=clock)
    allowed_ms: list[int] = []
    for _ in range(3_000):
        clock.advance(rng.choice([0, 0.001, 0.5, 7, 60, 400, 1_200]))
        t_ms = math.floor(clock() * 1000)
        expected = sum(1 for a in allowed_ms if a > t_ms - L.WINDOW_MS) < 4
        try:
            lim.admit("discover", "k")
            got = True
        except ApiError as e:
            assert e.status == 429
            got = False
        assert got == expected               # exact: brute-force model agrees
        if got:
            allowed_ms.append(t_ms)
    for t in allowed_ms:                     # guarantee over every rolling window
        assert sum(1 for a in allowed_ms if t - L.WINDOW_MS < a <= t) <= 4


def test_retry_after_is_exact():
    clock = FakeClock(T0)
    lim = Limiter(clock=clock)
    for _ in range(4):
        lim.admit("discover", "ip")
        clock.advance(20)
    clock.advance(100.5 - 80)                # now T0 + 100.5
    err = refused(lambda: lim.admit("discover", "ip"))
    assert err.retry_after_s == math.ceil(W - 100.5) == 3500
    clock.advance(3499.4)                    # 0.1 s before T0 + W
    assert refused(lambda: lim.admit("discover", "ip")).retry_after_s == 1


# --- ordering and admission ---------------------------------------------------------

def test_accepted_request_moves_key_to_end():
    clock = FakeClock(T0)
    lim = Limiter(clock=clock)
    for k in ("a", "b", "c"):
        lim.admit_general(k)
        clock.advance(1)
    lim.admit_general("a")
    assert list(lim._state.ip_store) == ["b", "c", "a"]
    assert_sorted_by_newest(lim._state.ip_store)


def test_order_follows_newest_timestamp_across_limits():
    clock = FakeClock(T0)
    lim = Limiter(clock=clock, ip_capacity=2)
    lim.admit_general("a")                   # a: general @T0
    clock.advance(10)
    lim.admit_general("b")                   # b: general @T0+10
    clock.advance(10)
    lim.admit("discover", "a")               # a: discover @T0+20 -> newest
    assert list(lim._state.ip_store) == ["b", "a"]
    assert lim._state.ip_store["a"].newest_ms == math.floor((T0 + 20) * 1000)
    assert_sorted_by_newest(lim._state.ip_store)
    # at T0+10+W b is expired; a is not (its newest is a discover, not general)
    clock.advance(W - 10)
    lim.admit_general("c")                   # store full: b removed, a kept
    assert list(lim._state.ip_store) == ["a", "c"]


def test_clock_is_read_inside_limiter_lock():
    holder = {}
    reads = []

    def clock():
        reads.append(holder["lim"]._lock.locked())
        return T0

    lim = Limiter(clock=clock)
    holder["lim"] = lim
    lim.admit_general("a")
    lim.admit("profile", "a", "s1")
    for _ in range(4):
        try:
            lim.admit("discover", "a")
        except ApiError:
            pass
    assert reads and all(reads)
    assert len(reads) == 6                   # exactly one read per admission


def test_fake_clock_cannot_move_backwards():
    clock = FakeClock(T0)
    clock.advance(0)
    clock.advance(5)
    with pytest.raises(ValueError):
        clock.advance(-0.001)
    assert clock() == T0 + 5


def test_rejected_request_does_not_record_move_or_extend_retention():
    clock = FakeClock(T0)
    lim = Limiter(clock=clock)
    for _ in range(4):
        lim.admit("discover", "a")
    clock.advance(1)
    lim.admit_general("b")
    clock.advance(1)
    before = snap(lim)
    newest_a = lim._state.ip_store["a"].newest_ms
    refused(lambda: lim.admit("discover", "a"))
    assert snap(lim) == before
    assert list(lim._state.ip_store) == ["a", "b"]       # a not moved
    assert lim._state.ip_store["a"].newest_ms == newest_a  # retention not extended


def test_request_rejected_by_one_limit_records_in_none():
    clock = FakeClock(T0)
    lim = Limiter(clock=clock)
    lim.admit("discover", "X", "s1")
    lim.admit("discover", "X", "s1")
    lim.admit("discover", "X", "s2")
    lim.admit("discover", "X", "s2")         # IP X: 4/4
    before = snap(lim)
    err = refused(lambda: lim.admit("discover", "X", "s3"))  # s3 would pass
    assert err.detail["scope"] == "ip"
    assert snap(lim) == before
    assert "s3" not in lim._state.session_store


def test_failed_admission_leaves_both_stores_unchanged():
    clock = FakeClock(T0)
    lim = Limiter(clock=clock)
    lim.admit("discover", "X", "s1")
    clock.advance(3)
    lim.admit("discover", "Y", "s1")         # session s1: 2/2
    clock.advance(3)
    lim.admit_general("Z")
    before = snap(lim)
    before_order = (list(lim._state.ip_store), list(lim._state.session_store))
    err = refused(lambda: lim.admit("discover", "X", "s1"))  # IP would pass
    assert err.detail["scope"] == "session"
    assert snap(lim) == before
    assert (list(lim._state.ip_store), list(lim._state.session_store)) == before_order


def test_unseen_key_not_created_when_request_rejected():
    clock = FakeClock(T0)
    lim = Limiter(clock=clock)
    lim.admit("discover", "X", "s1")
    lim.admit("discover", "X", "s1")
    refused(lambda: lim.admit("discover", "NEW-IP", "s1"))  # session full
    assert "NEW-IP" not in lim._state.ip_store
    for s in ("s2", "s3"):
        lim.admit("discover", "Y", s)
    lim.admit("discover", "Y", "s4")
    lim.admit("discover", "Y", "s4")         # Y: 4/4
    refused(lambda: lim.admit("discover", "Y", "NEW-SESSION"))
    assert "NEW-SESSION" not in lim._state.session_store


def _prepare_failure_case(fail_at):
    """Admission touching both stores with new keys: profile from a new IP
    with a new session (each step of prepare is a hook point)."""
    clock = FakeClock(T0)
    lim = Limiter(clock=clock)
    lim.admit("profile", "old-ip", "old-session")
    clock.advance(5)
    state_before = lim._state
    before = snap(lim)
    calls = []

    def hook(what):
        calls.append(what)
        if len(calls) == fail_at:
            raise MemoryError("injected")

    lim._prepare_hook = hook
    with pytest.raises(MemoryError):
        lim.admit("profile", "new-ip", "new-session")
    assert lim._state is state_before
    assert snap(lim) == before
    lim._prepare_hook = None
    lim.admit("profile", "new-ip", "new-session")   # nothing was consumed
    assert in_window(lim, "ip", "new-ip", "profile") == 1
    return calls


def test_prepare_failure_on_first_new_key_leaves_state_untouched():
    calls = _prepare_failure_case(1)
    assert calls == ["buffer"]               # failed building the first new key


def test_prepare_failure_after_one_new_key_leaves_state_untouched():
    calls = _prepare_failure_case(2)         # 1st new key built, insert fails
    assert calls == ["buffer", "insert"]


def test_prepare_failure_after_multiple_new_keys_leaves_state_untouched():
    # hook points: ip buffer, ip insert, session buffer, session insert
    calls = _prepare_failure_case(4)         # both new keys built, last insert fails
    assert calls == ["buffer", "insert", "buffer", "insert"]
    lim = Limiter(clock=FakeClock(T0))       # sanity: exactly 4 steps in total
    steps = []
    lim._prepare_hook = steps.append
    lim.admit("profile", "new-ip", "new-session")
    assert steps == ["buffer", "insert", "buffer", "insert"]


def test_live_state_is_never_mutated_before_commit():
    clock = FakeClock(T0)
    lim = Limiter(clock=clock)
    lim.admit("advisor", "ip", "s")
    clock.advance(1)
    old = lim._state
    before = snap(lim)
    seen = {}

    def before_commit():
        seen["same_object"] = lim._state is old
        seen["unchanged"] = snap(lim) == before

    lim._before_commit_hook = before_commit
    lim.admit("advisor", "ip", "s")
    assert seen == {"same_object": True, "unchanged": True}
    assert lim._state is not old
    assert in_window(lim, "ip", "ip", "advisor") == 2


class _CountingLimiter(Limiter):
    __slots__ = ("assignments",)

    def __setattr__(self, name, value):
        if name == "_state":
            object.__setattr__(self, "assignments",
                               getattr(self, "assignments", 0) + 1)
        object.__setattr__(self, name, value)


def test_every_commit_is_a_single_state_assignment():
    clock = FakeClock(T0)
    lim = _CountingLimiter(clock=clock)
    lim.assignments = 0                      # __init__ assigned once
    rng = random.Random(7)
    kept = []                                # (state object, its deep snapshot)
    commits = 0
    for i in range(300):
        clock.advance(rng.choice([0, 1, 30]))
        ident = id(lim._state)
        old = lim._state
        try:
            lim.admit(rng.choice(["discover", "profile", "advisor"]),
                      rng.choice(["a", "b"]), rng.choice(["s1", "s2", None]))
            committed = True
        except ApiError:
            committed = False
        if committed:
            commits += 1
            assert id(lim._state) != ident and lim._state is not old
        else:
            assert lim._state is old
        if i % 25 == 0:
            kept.append((lim._state, snap(lim)))
    assert lim.assignments == commits
    for state, frozen in kept:               # published snapshots never mutated
        assert (_store_snap(state.ip_store), _store_snap(state.session_store)) == frozen


def _full_size_state(t_ms):
    ip = OrderedDict()
    for i in range(L.IP_KEY_CAPACITY):
        ip[f"10.{i // 65536}.{(i // 256) % 256}.{i % 256}"] = KeyState(
            t_ms, t_ms, {"general": array("I", [0])})
    sess = OrderedDict()
    for i in range(L.SESSION_KEY_CAPACITY):
        sess[f"session-{i:032d}"] = KeyState(t_ms, t_ms, {"advisor": array("I", [0])})
    return LimiterState(ip, sess)


def test_snapshot_commit_cost_within_budget():
    clock = FakeClock(T0)
    lim = Limiter(clock=clock)
    lim._state = _full_size_state(math.floor(T0 * 1000))
    clock.advance(1)
    durations = []
    for i in range(7):                       # copies both full-size stores
        ip = f"10.0.0.{i}"
        t = time.perf_counter()
        lim.admit("advisor", ip, f"session-{i:032d}")
        durations.append(time.perf_counter() - t)
    assert len(lim._state.ip_store) == L.IP_KEY_CAPACITY
    assert len(lim._state.session_store) == L.SESSION_KEY_CAPACITY
    assert sorted(durations)[len(durations) // 2] <= 0.005   # median <= 5 ms


def test_long_lived_key_rebases_epoch_without_overflow():
    clock = FakeClock(T0)
    lim = Limiter(clock=clock)
    epochs = set()
    for _ in range(60 * 48):                 # every 30 minutes for 60 days
        lim.admit_general("monitor")
        ks = lim._state.ip_store["monitor"]
        epochs.add(ks.epoch_ms)
        assert all(o < 2 ** 32 for b in ks.bufs.values() for o in b)
        assert in_window(lim, "ip", "monitor", "general") <= 2
        clock.advance(1800)
    assert len(epochs) > 1                   # rebased at least once (60 d > 24.8 d)
    # the limit is still exact after rebasing
    assert in_window(lim, "ip", "monitor", "general") == 1   # only t-30min left
    for _ in range(599):
        lim.admit_general("monitor")
    refused(lambda: lim.admit_general("monitor"))


def test_general_limit_not_rolled_back_by_endpoint_rejection():
    clock = FakeClock(T0)
    lim = Limiter(clock=clock)
    for _ in range(4):
        lim.admit_general("ip")
        lim.admit("discover", "ip")
    lim.admit_general("ip")                  # group 1 admitted
    refused(lambda: lim.admit("discover", "ip"))   # group 2 rejected
    assert in_window(lim, "ip", "ip", "general") == 5


# --- concurrency ---------------------------------------------------------------

def test_concurrent_admissions_preserve_order_counts_and_capacity():
    clock = SteppingClock(step=5.0)          # 50 x 40 admissions span > 1 window
    lim = Limiter(clock=clock, ip_capacity=20, session_capacity=15)
    barrier = threading.Barrier(50)
    outcomes = []
    lock = threading.Lock()

    def worker(seed):
        rng = random.Random(seed)
        barrier.wait()
        for _ in range(40):
            try:
                lim.admit("discover", f"ip{rng.randrange(30)}", f"s{rng.randrange(25)}")
                r = "ok"
            except ApiError as e:
                r = e.code
            with lock:
                outcomes.append(r)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(50)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(outcomes) == 2000
    assert set(outcomes) == {"ok", "rate_limited", "server_at_capacity"}
    st = lim._state
    assert len(st.ip_store) <= 20 and len(st.session_store) <= 15
    assert_sorted_by_newest(st.ip_store)
    assert_sorted_by_newest(st.session_store)
    for k in st.ip_store:
        assert in_window(lim, "ip", k, "discover") <= 4
    for k in st.session_store:
        assert in_window(lim, "session", k, "discover") <= 2
    for ks in list(st.ip_store.values()) + list(st.session_store.values()):
        assert all(len(b) <= 4 for b in ks.bufs.values())  # buffers bounded by N


# --- capacity and cleanup -------------------------------------------------------------

def _full_store(cap=3):
    clock = FakeClock(T0)
    lim = Limiter(clock=clock, ip_capacity=cap)
    for i in range(cap):
        lim.admit_general(f"k{i}")
        clock.advance(10)
    return lim, clock


def test_existing_key_works_when_store_full():
    lim, clock = _full_store()
    lim.admit_general("k0")
    for _ in range(4):
        lim.admit("discover", "k1")
    err = refused(lambda: lim.admit("discover", "k1"))     # its own limit, not 503
    assert err.code == "rate_limited"


def test_new_key_rejected_when_store_full():
    lim, clock = _full_store()                # k0@T0, k1@T0+10, k2@T0+20; now T0+30
    before = snap(lim)
    err = refused(lambda: lim.admit_general("new"), status=503)
    assert err.code == "server_at_capacity"
    assert err.detail == {"resource": "rate_limit_tracking"}
    assert err.retry_after_s == W - 30        # until the front key (k0) expires
    assert snap(lim) == before


def test_expired_keys_free_capacity():
    lim, clock = _full_store()
    clock.advance(W - 30)                     # now T0+W: k0 expired (newest <= t-W)
    lim.admit_general("new")
    assert list(lim._state.ip_store) == ["k1", "k2", "new"]


def test_concurrent_new_keys_never_exceed_capacity():
    lim = Limiter(clock=FakeClock(T0), ip_capacity=10)
    barrier = threading.Barrier(50)
    results = []

    def worker(i):
        barrier.wait()
        try:
            lim.admit_general(f"ip{i}")
            results.append("ok")
        except ApiError as e:
            results.append(e.detail.get("resource"))

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(50)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert results.count("ok") == 10
    assert results.count("rate_limit_tracking") == 40
    assert len(lim._state.ip_store) == 10


def test_cleanup_pops_only_expired_keys_from_front():
    clock = FakeClock(T0)
    lim = Limiter(clock=clock, ip_capacity=4)
    for k in ("a", "b", "c"):                 # a@T0, b@T0+10, c@T0+20
        lim.admit_general(k)
        clock.advance(10)
    clock.advance(W - 30 + 15)                # t-W = T0+15: a, b expired; c active
    lim.admit_general("d")                    # store not full: no cleanup yet
    assert list(lim._state.ip_store) == ["a", "b", "c", "d"]
    lim.admit_general("e")                    # full: pops a, b; stops at c
    assert list(lim._state.ip_store) == ["c", "d", "e"]


def test_active_key_never_evicted_randomized():
    rng = random.Random(20261107)
    clock = FakeClock(T0)
    cap = 5
    lim = Limiter(clock=clock, ip_capacity=cap)
    model: dict[str, list[int]] = {}          # brute force: allowed times per key
    seen_outcomes = set()
    for _ in range(10_000):
        clock.advance(rng.choice([0, 1, 30, 300, 900, 2_000]))
        key = f"k{rng.randrange(12)}"
        t_ms = math.floor(clock() * 1000)
        cutoff = t_ms - L.WINDOW_MS
        active = {k for k, ts in model.items() if ts and ts[-1] > cutoff}
        store = lim._state.ip_store
        # every active key is tracked, with exactly the model's in-window entries
        for k in active:
            assert k in store
            ks = store[k]
            buf, start = ks.window("discover", cutoff)
            assert [o + ks.epoch_ms for o in buf[start:]] == \
                   [a for a in model[k] if a > cutoff]
        in_win = sum(1 for a in model.get(key, []) if a > cutoff)
        if key in store:
            expected = "ok" if in_win < 4 else "rate_limited"
        else:
            expected = "ok" if len(active) < cap else "server_at_capacity"
        try:
            lim.admit("discover", key)
            got = "ok"
        except ApiError as e:
            got = e.code
        assert got == expected
        seen_outcomes.add(got)
        if got == "ok":
            model.setdefault(key, []).append(t_ms)
        assert len(lim._state.ip_store) <= cap
        assert_sorted_by_newest(lim._state.ip_store)
    assert seen_outcomes == {"ok", "rate_limited", "server_at_capacity"}


# --- client address and configuration -------------------------------------------------

def _request(xff=None, peer="9.9.9.9"):
    from starlette.requests import Request
    headers = [(b"x-forwarded-for", v.encode()) for v in ([xff] if isinstance(xff, str)
                                                         else (xff or []))]
    return Request({"type": "http", "method": "GET", "path": "/", "headers": headers,
                    "client": (peer, 1234), "query_string": b""})


def test_client_ip_honours_trusted_proxy_hops():
    r = _request("1.1.1.1, 2.2.2.2")
    assert client_ip(r, 0) == "9.9.9.9"      # default: the TCP peer, header ignored
    assert client_ip(r, 1) == "2.2.2.2"
    assert client_ip(r, 2) == "1.1.1.1"
    assert client_ip(r, 3) == "9.9.9.9"      # too few entries: the peer address
    assert client_ip(_request(["1.1.1.1", "3.3.3.3"]), 1) == "3.3.3.3"  # repeated header
    assert client_ip(_request(None), 1) == "9.9.9.9"


def test_trusted_proxy_hops_rejects_invalid_values(monkeypatch):
    from backend.app.config import ConfigError, load_settings
    Settings(groq_api_key="k", trusted_proxy_hops=0).validate()
    Settings(groq_api_key="k", trusted_proxy_hops=2).validate()
    for bad in (-1, "abc", 1.5, True):
        with pytest.raises(ConfigError, match="TRUSTED_PROXY_HOPS"):
            Settings(groq_api_key="k", trusted_proxy_hops=bad).validate()
    for raw, ok in (("abc", False), ("-1", False), ("2", True), ("", True)):
        monkeypatch.setenv("TRUSTED_PROXY_HOPS", raw)
        s = load_settings()
        s.groq_api_key = "k"
        if ok:
            s.validate()
        else:
            with pytest.raises(ConfigError, match="TRUSTED_PROXY_HOPS"):
                s.validate()
    monkeypatch.delenv("TRUSTED_PROXY_HOPS")
    assert load_settings().trusted_proxy_hops == 0


def test_memory_within_measured_bounds():
    """§11.2.1 measured figures (CPython 3.13.3, tracemalloc): 10,000 full IP
    keys 44.3 MB, 2,000 full session keys 3.7 MB, 500 full IP keys 2.2 MB.
    The structure must stay within those bounds (+10%)."""
    import secrets

    def full_key(table):
        return KeyState(0, 0, {n: array("I", range(cap)) for n, cap in table.items()})

    cases = [
        (10_000, L.IP_LIMITS, lambda i: f"203.0.{i // 256}.{i % 256}", 44.3),
        (2_000, L.SESSION_LIMITS, lambda i: secrets.token_urlsafe(24), 3.7),
        (500, L.IP_LIMITS, lambda i: f"203.0.{i // 256}.{i % 256}", 2.2),
    ]
    for n, table, keyf, measured_mb in cases:
        keys = [keyf(i) for i in range(n)]
        tracemalloc.start()
        try:
            store = OrderedDict((k, full_key(table)) for k in keys)
            used_mb = tracemalloc.get_traced_memory()[0] / 1e6
        finally:
            tracemalloc.stop()
        assert len(store) == n
        # payload alone (4 bytes per timestamp) is a hard floor
        floor_mb = n * sum(table.values()) * 4 / 1e6
        assert floor_mb < used_mb <= measured_mb * 1.10, (n, used_mb, measured_mb)
        del store


# --- search budget (§11.2.3) -------------------------------------------------------

def test_search_budget_rolls_off_after_24h():
    clock = FakeClock(T0)
    b = SearchBudget(200_000, clock=clock)
    b.record(50_000)
    clock.advance(3_600)
    b.record(30_000)
    assert b.spent() == 80_000 and b.remaining() == 120_000
    clock.advance(86_400 - 3_600 - 0.001)
    assert b.spent() == 80_000
    clock.advance(0.001)                      # the first entry is 24 h old
    assert b.spent() == 30_000
    clock.advance(3_600)
    assert b.spent() == 0 and b.remaining() == 200_000


def test_search_budget_concurrent_record():
    b = SearchBudget(10_000_000, clock=FakeClock(T0))
    barrier = threading.Barrier(20)

    def worker():
        barrier.wait()
        for _ in range(500):
            b.record(7)

    threads = [threading.Thread(target=worker) for _ in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert b.spent() == 20 * 500 * 7


def test_search_budget_threshold_below_12000():
    b = SearchBudget(8_000, clock=FakeClock(T0))
    assert b.threshold() == 8_000 and not b.exhausted()
    b.record(1)
    assert b.exhausted()                      # 7,999 < min(12,000, 8,000)
    big = SearchBudget(200_000, clock=FakeClock(T0))
    assert big.threshold() == 12_000
    big.record(188_000)
    assert not big.exhausted()                # exactly 12,000 left
    big.record(1)
    assert big.exhausted()
    assert Settings(discovery_token_budget=8_000).search_budget_threshold == 8_000
    assert Settings().search_budget_threshold == 12_000


# --- permanent GroqCallBudget & transport enforcement ------------------------

class _MockHttpJsonResponse:
    def __init__(self, payload: dict):
        import json
        self._body = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


def _mock_http_err(code: int, *, headers: dict[str, str] | None = None, body: bytes = b""):
    import io
    import urllib.error
    return urllib.error.HTTPError(
        url="https://api.groq.com/openai/v1/chat/completions",
        code=code,
        msg=f"HTTP {code}",
        hdrs=headers or {},
        fp=io.BytesIO(body),
    )


def test_startup_wires_groq_call_budget_from_env(monkeypatch):
    """main.py startup wiring honors GROQ_CALL_BUDGET=30 and leaves unset uncapped."""
    import backend.app.main as main_mod
    from backend.app.config import load_settings

    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setenv("GROQ_CALL_BUDGET", "30")
    s30 = load_settings()
    main_mod._apply_startup_budgets(s30)
    assert L.get_groq_call_budget().max_calls == 30
    assert L.get_groq_call_budget().remaining() == 30

    monkeypatch.delenv("GROQ_CALL_BUDGET", raising=False)
    s_default = load_settings()
    main_mod._apply_startup_budgets(s_default)
    assert L.get_groq_call_budget().max_calls is None
    assert L.get_groq_call_budget().remaining() is None


def test_zero_groq_call_budget_blocks_all_outgoing_requests(monkeypatch):
    from backend.app.discovery.base import DiscoveryService
    from backend.app.discovery.groq_search import GroqSearchProvider, SharedSearchBudgetExhaustedError
    from backend.app.llm.base import LLMChain, QuotaExhaustedError
    from backend.app.llm.groq import GroqProvider
    from backend.app.schemas import DiscoveryStatus

    L.configure_groq_call_budget(0)
    urlopen_calls = 0

    def fail_if_called(req, timeout=180):
        nonlocal urlopen_calls
        urlopen_calls += 1
        raise AssertionError("urlopen must never be reached when budget is 0")

    monkeypatch.setattr("urllib.request.urlopen", fail_if_called)

    chain = LLMChain([GroqProvider("openai/gpt-oss-120b", "fake-key")], sleep_fn=lambda _s: None)
    with pytest.raises(QuotaExhaustedError):
        chain.complete([{"role": "user", "content": "hi"}])

    search = GroqSearchProvider("fake-key")
    with pytest.raises(SharedSearchBudgetExhaustedError):
        search.discover("q")

    svc = DiscoveryService(primary=search)
    res = svc.discover_run([{"theme": "scholarship:funded", "query": "q1"}])
    assert res.status == DiscoveryStatus.BUDGET_EXHAUSTED
    assert urlopen_calls == 0
    assert L.get_groq_call_budget().spent() == 0
    assert L.get_groq_call_budget().rejected() == 3


def test_groq_call_budget_30_blocks_31st_and_prevents_bypass_across_pipeline(monkeypatch):
    """ProfileAnalyzer (repair), GroqSearchProvider (429 retry), EvidenceExtractor (repair+failover),
    and AdvisorService share one GroqCallBudget(30); attempt #31 is blocked BEFORE urlopen."""
    import json
    from types import SimpleNamespace
    from backend.app.advisor.chat import AdvisorError, AdvisorService
    from backend.app.analysis.profile_analyzer import ProfileAnalyzer
    from backend.app.discovery.base import DiscoveryService
    from backend.app.discovery.groq_search import GroqSearchProvider
    from backend.app.llm.base import LLMChain, QuotaExhaustedError
    from backend.app.llm.groq import GroqProvider
    from backend.app.schemas import DiscoveryStatus, ProfileInput
    from backend.app.verification.extract import EvidenceExtractor

    budget = L.configure_groq_call_budget(30)
    urlopen_calls = 0

    profile_json = json.dumps({
        "summary": "CS student seeking funded ML Master's.",
        "user_evidence": [{"kind": "degree", "value": "BSc CS"}],
        "goals": ["Funded Master's in ML"],
        "constraints": [],
        "signal_to_explore": [],
        "section_assessments": {},
        "preparation_priorities": [],
        "profile_uncertainties": [],
        "search_signals": {
            "target_field": "Machine Learning",
            "target_degree": "Master's",
            "funding_requirement": "fully funded",
            "objectives": [{
                "id": "o1",
                "type": "degree_program",
                "field": "Machine Learning",
                "level": "Master's",
                "compensation": "paid",
                "horizon": "now",
                "quote": "A fully funded Master's in ML",
                "source_fields": ["immediate_priority"],
            }],
        },
    })
    verify_json = json.dumps({
        "evidence": [{
            "category": "funding",
            "value": "full tuition waiver and stipend",
            "snippet": "full tuition waiver and stipend",
            "explicit": True,
        }]
    })
    advisor_json = json.dumps({"answer": "Apply to c1."})

    def fake_urlopen(req, timeout=180):
        nonlocal urlopen_calls
        urlopen_calls += 1
        payload = json.loads(req.data.decode("utf-8"))
        if payload.get("tools"):
            if urlopen_calls == 4:
                raise _mock_http_err(429, headers={"Retry-After": "1"})
            return _MockHttpJsonResponse({
                "choices": [{
                    "message": {
                        "role": "assistant",
                        "content": '```json\n[{"name": "ML Scholarship", "url": "https://example.edu/ml"}]\n```',
                    },
                }],
                "usage": {"total_tokens": 50},
            })
        system_prompt = (payload.get("messages") or [{}])[0].get("content", "")
        if "strategic profile analyst" in system_prompt:
            if urlopen_calls == 1:
                raise _mock_http_err(429)  # retry consumes #1 before succeeding on #2 or failover #3
            if urlopen_calls == 2:
                return _MockHttpJsonResponse({"choices": [{"message": {"content": "{bad"}}]})
            return _MockHttpJsonResponse({"choices": [{"message": {"content": profile_json}}]})
        if "strategic education & opportunity advisor" in system_prompt:
            return _MockHttpJsonResponse({"choices": [{"message": {"content": advisor_json}}]})
        if "verify" in system_prompt.lower() or "claims" in system_prompt.lower():
            if urlopen_calls == 6:
                return _MockHttpJsonResponse({"choices": [{"message": {"content": "{bad"}}]})
            return _MockHttpJsonResponse({"choices": [{"message": {"content": verify_json}}]})
        return _MockHttpJsonResponse({"choices": [{"message": {"content": "ok"}}]})

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)

    chain = LLMChain(
        [
            GroqProvider("openai/gpt-oss-120b", "fake-key"),
            GroqProvider("openai/gpt-oss-20b", "fake-key"),
        ],
        sleep_fn=lambda _s: None,
    )
    # 1-3: ProfileAnalyzer (429 retry + malformed JSON repair/failover)
    analysis = ProfileAnalyzer(chain).analyze(ProfileInput(immediate_priority="A fully funded Master's in ML"))
    assert analysis.search_signals.target_field == "Machine Learning"

    # 4-5: GroqSearchProvider (429 retry + success)
    search = GroqSearchProvider("fake-key")
    svc = DiscoveryService(primary=search)
    dres = svc.discover_run([{"theme": "degree:funded", "query": "funded ML masters"}])
    assert dres.status == DiscoveryStatus.SUCCESS

    # 6-7: EvidenceExtractor (malformed JSON -> repair/failover)
    extractor = EvidenceExtractor(chain, max_repair_attempts=1)
    outcome = extractor.extract_detailed("full tuition waiver and stipend", "https://example.edu/ml", True)
    assert len(outcome.drafts) == 1

    # 8: AdvisorService
    advisor = AdvisorService(chain)
    adv_resp = advisor.chat(
        SimpleNamespace(data={"chat": []}),
        "Should I apply?",
        'DATA\nrecommended_application_target_ids: ["c1"]\nDATA',
        {"c1"},
        None,
        recommended_ids={"c1"},
    )
    assert "c1" in adv_resp.answer
    assert urlopen_calls == 8
    assert budget.spent() == 8

    # Consume calls 9..30 across chat & search
    while budget.spent() < 29:
        chain.complete([{"role": "user", "content": "ping"}])
    assert svc.discover_run([{"theme": "degree:funded", "query": "q30"}]).status == DiscoveryStatus.SUCCESS
    assert urlopen_calls == 30
    assert budget.spent() == 30
    assert budget.remaining() == 0

    # Attempt #31 across LLMChain, Verification, Advisor, and Discovery must block BEFORE urlopen
    with pytest.raises(QuotaExhaustedError):
        chain.complete([{"role": "user", "content": "ping 31"}])
    v31 = extractor.extract_detailed("full tuition waiver", "https://example.edu/ml", True)
    assert v31.transient is True
    with pytest.raises(AdvisorError):
        advisor.chat(
            SimpleNamespace(data={"chat": []}),
            "Follow-up?",
            'DATA\nrecommended_application_target_ids: ["c1"]\nDATA',
            {"c1"},
            None,
            recommended_ids={"c1"},
        )
    res_31 = svc.discover_run([{"theme": "degree:funded", "query": "q31"}])
    assert res_31.status == DiscoveryStatus.BUDGET_EXHAUSTED
    assert res_31.shared_budget_stopped is True
    assert urlopen_calls == 30


def test_failed_transport_does_not_refund_reserved_slot(monkeypatch):
    """An accepted reservation that enters urlopen stays consumed even on HTTP 500 or URLError."""
    import urllib.error
    from backend.app.discovery.groq_search import GroqSearchProvider, SharedSearchBudgetExhaustedError
    from backend.app.llm.base import LLMChain, QuotaExhaustedError
    from backend.app.llm.groq import GroqProvider

    budget = L.configure_groq_call_budget(2)

    calls = 0

    def failing_urlopen(req, timeout=180):
        nonlocal calls
        calls += 1
        if calls == 1:
            raise _mock_http_err(500)
        raise urllib.error.URLError("connection reset")

    monkeypatch.setattr("urllib.request.urlopen", failing_urlopen)

    chain = LLMChain([GroqProvider("openai/gpt-oss-120b", "fake-key")], sleep_fn=lambda _s: None)
    with pytest.raises(QuotaExhaustedError):
        chain.complete([{"role": "user", "content": "hi"}])
    assert calls == 2
    assert budget.spent() == 2
    assert budget.remaining() == 0

    with pytest.raises(SharedSearchBudgetExhaustedError):
        GroqSearchProvider("fake-key").discover("q")
    assert calls == 2


def test_per_request_budget_blocks_verification_cascade_and_retries_atomically(monkeypatch):
    """Multi-attempt EvidenceExtractor + LLMChain fallback/retry halts BEFORE urlopen exceeding max_calls."""
    from backend.app.llm.base import LLMChain
    from backend.app.llm.groq import GroqProvider
    from backend.app.verification.extract import EvidenceExtractor

    budget = L.configure_groq_call_budget(19)
    for idx in range(15):
        assert budget.reserve_slot("seed", f"seed-{idx}") is not None

    urlopen_attempts: list[str] = []

    def fake_urlopen(req, timeout=180):
        import json
        payload = json.loads(req.data.decode("utf-8"))
        urlopen_attempts.append(payload["model"])
        if len(urlopen_attempts) in (1, 3):
            raise _mock_http_err(429, headers={"Retry-After": "1"})
        return _MockHttpJsonResponse({
            "choices": [{"message": {"content": "not valid json"}}],
            "usage": {"total_tokens": 50},
        })

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)

    chain = LLMChain(
        [
            GroqProvider("openai/gpt-oss-120b", "fake-key"),
            GroqProvider("openai/gpt-oss-20b", "fake-key"),
            GroqProvider("qwen/qwen3.8-27b", "fake-key"),
        ],
        sleep_fn=lambda _s: None,
    )
    extractor = EvidenceExtractor(chain, max_repair_attempts=2)
    outcome = extractor.extract_detailed(
        "Official scholarship page text covering full tuition.",
        "https://example.edu/scholarship",
        True,
    )

    assert len(urlopen_attempts) == 4
    assert outcome.transient is True
    assert "limit reached" in (outcome.warning or "").lower()
    assert budget.spent() == 19
    assert budget.remaining() == 0


def test_concurrent_llm_and_browser_search_cannot_exceed_groq_call_budget(monkeypatch):
    """20 concurrent LLM + browser_search threads against max_calls=10 execute exactly 10 urlopens."""
    import json
    from backend.app.discovery.groq_search import GroqSearchProvider, SharedSearchBudgetExhaustedError
    from backend.app.llm.base import LLMChain, QuotaExhaustedError
    from backend.app.llm.groq import GroqProvider

    budget = L.configure_groq_call_budget(10)
    lock = threading.Lock()
    executed: list[tuple[str, str]] = []
    outcomes: list[bool] = []
    barrier = threading.Barrier(20)

    def fake_urlopen(req, timeout=180):
        payload = json.loads(req.data.decode("utf-8"))
        channel = "browser_search" if payload.get("tools") else "llm_chat"
        with lock:
            executed.append((channel, payload["model"]))
        if channel == "browser_search":
            return _MockHttpJsonResponse({
                "choices": [{"message": {"role": "assistant", "content": "[]"}}],
                "usage": {"total_tokens": 50},
            })
        return _MockHttpJsonResponse({
            "choices": [{"message": {"content": "ok"}}],
            "usage": {"total_tokens": 10},
        })

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)

    def _run_llm(idx: int):
        chain = LLMChain([GroqProvider(f"model-llm-{idx}", "fake-key")], sleep_fn=lambda _s: None)
        barrier.wait(timeout=5.0)
        try:
            chain.complete([{"role": "user", "content": "hi"}])
            with lock:
                outcomes.append(True)
        except QuotaExhaustedError:
            with lock:
                outcomes.append(False)

    def _run_search(idx: int):
        search = GroqSearchProvider("fake-key", model=f"model-search-{idx}")
        barrier.wait(timeout=5.0)
        try:
            search.discover(f"query {idx}")
            with lock:
                outcomes.append(True)
        except SharedSearchBudgetExhaustedError:
            with lock:
                outcomes.append(False)

    threads = [
        *[threading.Thread(target=_run_llm, args=(i,)) for i in range(10)],
        *[threading.Thread(target=_run_search, args=(i,)) for i in range(10)],
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=5.0)
        assert not t.is_alive()

    assert outcomes.count(True) == 10
    assert outcomes.count(False) == 10
    assert len(executed) == 10
    assert budget.spent() == 10
    assert budget.rejected() == 10
    assert budget.remaining() == 0
    ledger = budget.ledger()
    assert len(ledger) == 10
    assert [e["seq"] for e in ledger] == list(range(1, 11))
    assert {(e["channel"], e["model"]) for e in ledger} == set(executed)


def test_release_slot_ownership_preserves_later_thread_reservation_deterministically():
    """Reproduces the A-reserves -> B-reserves -> A-rolls-back race using Events."""
    budget = L.GroqCallBudget(max_calls=5)
    a_reserved = threading.Event()
    b_reserved = threading.Event()
    tokens: dict[str, int | None] = {}

    def thread_a():
        tok = budget.reserve_slot("llm_chat", "model-a")
        tokens["a"] = tok
        a_reserved.set()
        assert b_reserved.wait(timeout=5.0)
        assert tok is not None
        assert budget.release_slot(tok) is True
        assert budget.release_slot(tok) is False

    def thread_b():
        assert a_reserved.wait(timeout=5.0)
        tok = budget.reserve_slot("browser_search", "model-b")
        tokens["b"] = tok
        b_reserved.set()

    ta = threading.Thread(target=thread_a)
    tb = threading.Thread(target=thread_b)
    ta.start()
    tb.start()
    ta.join(timeout=5.0)
    tb.join(timeout=5.0)
    assert not ta.is_alive() and not tb.is_alive()

    assert tokens["a"] == 1
    assert tokens["b"] == 2
    assert budget.spent() == 1
    assert budget.remaining() == 4
    assert budget.rejected() == 1
    assert budget.ledger() == [{"seq": 2, "channel": "browser_search", "model": "model-b"}]

    tok_c = budget.reserve_slot("llm_chat", "model-c")
    assert tok_c == 3
    assert budget.spent() == 2
    assert budget.remaining() == 3
    assert budget.ledger() == [
        {"seq": 2, "channel": "browser_search", "model": "model-b"},
        {"seq": 3, "channel": "llm_chat", "model": "model-c"},
    ]
