"""Phase 2B S2 — concurrency slots, discovery contention and LLM busy versus
quota (spec §11.2.2, §11.2.2.1–§11.2.2.3).

Deterministic: fake providers and transports block on threading.Event, real
threads start behind a threading.Barrier, a recorder tracks the highest
concurrency seen, and nothing calls time.sleep. Timeouts use short slot waits."""
import json
import random
import threading
from contextlib import ExitStack, contextmanager

import pytest

from backend.app import limits
from backend.app.discovery.base import (DiscoveryResult, DiscoveryService,
                                        DiscoveryStatus)
from backend.app.limits import (LLMBusyError, SearchSlotBusyError, SlotBusyError,
                                Slots, VerifyBusyError)
from backend.app.llm.base import (LLMChain, LLMError, LLMResponse,
                                  QuotaExhaustedError, RateLimitError)
from backend.app.schemas import OpportunityCandidate
from backend.app.verification.extract import EvidenceExtractor
from backend.app.verification.fetcher import FetchResult
from backend.app.verification.pipeline import VerificationService
from backend.tests.fakes import FakeLLM, FakeSearch

WAIT = 5.0          # generous upper bound for events that are expected to happen
SHORT = 0.05        # slot wait used where a timeout is the expected outcome


def install(monkeypatch, slots=None, **wait_s):
    slots = slots or Slots(wait_s=wait_s or None)
    monkeypatch.setattr(limits, "_slots", slots)
    return slots


class Recorder:
    """Counts concurrent entries; each entry blocks until ``release`` is set."""

    def __init__(self):
        self._lock = threading.Lock()
        self.active = 0
        self.max = 0
        self.total = 0
        self.entered = threading.Semaphore(0)
        self.release = threading.Event()

    def enter_and_block(self):
        with self._lock:
            self.active += 1
            self.total += 1
            self.max = max(self.max, self.active)
        self.entered.release()
        assert self.release.wait(WAIT)
        with self._lock:
            self.active -= 1

    def wait_entered(self, n):
        for _ in range(n):
            assert self.entered.acquire(timeout=WAIT)


class BlockingLLM(FakeLLM):
    def __init__(self, recorder, name="blocking"):
        super().__init__(name)
        self.recorder = recorder

    def complete(self, messages, **k):
        self.calls += 1
        self.recorder.enter_and_block()
        return LLMResponse(content='{"evidence": []}', provider=self.name, model="fake")


def run_threads(targets):
    errors = []

    def wrap(fn):
        def inner():
            try:
                fn()
            except BaseException as e:      # noqa: BLE001 - recorded for the test
                errors.append(e)
        return inner

    threads = [threading.Thread(target=wrap(t)) for t in targets]
    for t in threads:
        t.start()
    return threads, errors


def join(threads):
    for t in threads:
        t.join(WAIT)
        assert not t.is_alive()


def candidate(cid="c1", url="https://aims.ac.za/programmes"):
    return OpportunityCandidate(name=f"Opp {cid}", url=url, source="live_search",
                                discovered_via="fake", candidate_id=cid)


# --- types ------------------------------------------------------------------------

def test_busy_error_types_are_not_quota_or_llm_errors():
    for cls, slot, retry in ((LLMBusyError, "llm", 15), (SearchSlotBusyError, "search", 30),
                             (VerifyBusyError, "verify", 15)):
        e = cls()
        assert isinstance(e, SlotBusyError) and isinstance(e, Exception)
        assert not isinstance(e, QuotaExhaustedError)
        assert not isinstance(e, LLMError)
        assert e.slot == slot and e.retry_after_s == retry
    assert limits.SLOT_CAPACITY == {"search": 1, "llm": 3, "verify": 2}
    assert limits.SLOT_WAIT_S == {"search": 10.0, "llm": 10.0, "verify": 2.0}


# --- capacity ---------------------------------------------------------------------

def test_llm_capacity_three_and_fourth_enters_when_one_releases(monkeypatch):
    slots = install(monkeypatch)
    rec = Recorder()
    chain = LLMChain([BlockingLLM(rec)])
    barrier = threading.Barrier(4)

    def call():
        barrier.wait()
        chain.complete([{"role": "user", "content": "x"}])

    threads, errors = run_threads([call] * 4)
    rec.wait_entered(3)
    assert rec.active == 3 and slots.free("llm") == 0
    assert not rec.entered.acquire(timeout=0.2)      # the 4th is waiting for a slot
    rec.release.set()
    join(threads)
    assert not errors and rec.total == 4 and rec.max == 3
    assert slots.free("llm") == 3


class BlockingVerification(VerificationService):
    def __init__(self, recorder):
        super().__init__(fetcher=None, extractor=None)
        self.recorder = recorder

    def verify(self, c):
        self.recorder.enter_and_block()
        return c.candidate_id


def test_verify_capacity_two(monkeypatch):
    slots = install(monkeypatch)
    rec = Recorder()
    svc = BlockingVerification(rec)
    barrier = threading.Barrier(3)

    def call():
        barrier.wait()
        svc.verify_many([candidate()], limit=1)

    threads, errors = run_threads([call] * 3)
    rec.wait_entered(2)
    assert rec.active == 2 and slots.free("verify") == 0
    assert not rec.entered.acquire(timeout=0.2)
    rec.release.set()
    join(threads)
    assert not errors and rec.total == 3 and rec.max == 2
    assert slots.free("verify") == 2


# --- timeouts, exceptions, early return ------------------------------------------------

@pytest.mark.parametrize("name,err", [("llm", LLMBusyError), ("search", SearchSlotBusyError),
                                      ("verify", VerifyBusyError)])
def test_timeout_raises_subclass_and_leaves_capacity_unchanged(monkeypatch, name, err):
    slots = Slots(wait_s={name: SHORT})
    with ExitStack() as stack:
        for _ in range(slots.capacity[name]):
            stack.enter_context(slots.hold(name))
        assert slots.free(name) == 0
        with pytest.raises(err):
            with slots.hold(name):
                raise AssertionError("must not enter")
        assert slots.free(name) == 0                  # the timeout took nothing
    assert slots.free(name) == slots.capacity[name]


def test_exception_and_early_return_release_the_slot():
    slots = Slots()
    with pytest.raises(RuntimeError):
        with slots.hold("llm"):
            raise RuntimeError("boom")
    assert slots.free("llm") == 3

    class Interrupt(BaseException):
        pass

    with pytest.raises(Interrupt):
        with slots.hold("verify"):
            raise Interrupt()
    assert slots.free("verify") == 2

    def early():
        with slots.hold("search"):
            return "early"

    assert early() == "early" and slots.free("search") == 1


# --- nesting, backoff -----------------------------------------------------------------

class RecordingSlots(Slots):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.log = []

    @contextmanager
    def hold(self, name, wait_s=None):
        with super().hold(name, wait_s):
            self.log.append(("acquire", name))
            try:
                yield
            finally:
                self.log.append(("release", name))


class GateFetcher:
    def __init__(self, gate_check):
        self.gate_check = gate_check

    def fetch(self, url):
        self.gate_check()
        return FetchResult(requested_url=url, final_url=url, status=200,
                           content_type="text/html", text="Applications close 1 May 2027.")


def test_nesting_order_and_llm_free_during_blocked_fetch(monkeypatch):
    slots = install(monkeypatch, RecordingSlots())
    seen = {}

    def during_fetch():
        seen["llm_free"] = slots.free("llm")
        seen["verify_free"] = slots.free("verify")

    llm = FakeLLM("p1", content='{"evidence": []}')
    svc = VerificationService(fetcher=GateFetcher(during_fetch),
                              extractor=EvidenceExtractor(LLMChain([llm])))
    svc.verify_many([candidate()], limit=1)
    assert seen == {"llm_free": 3, "verify_free": 1}
    assert llm.calls >= 1
    assert slots.log[:2] == [("acquire", "verify"), ("acquire", "llm")]
    assert slots.log[-2:] == [("release", "llm"), ("release", "verify")]  # innermost first
    assert slots.free("llm") == 3 and slots.free("verify") == 2


def test_llm_slot_free_during_backoff_sleep(monkeypatch):
    slots = install(monkeypatch)
    free_during_sleep = []

    class Flaky(FakeLLM):
        def complete(self, messages, **k):
            self.calls += 1
            assert slots.free("llm") == 2            # held during the attempt
            if self.calls == 1:
                raise RateLimitError("429")
            return LLMResponse(content="ok", provider=self.name, model="fake")

    chain = LLMChain([Flaky("p1")],
                     sleep_fn=lambda s: free_during_sleep.append(slots.free("llm")))
    assert chain.complete([{"role": "user", "content": "x"}]).content == "ok"
    assert free_during_sleep == [3]


# --- busy stops work ---------------------------------------------------------------------

def _patch_urlopen(monkeypatch, on_call):
    import urllib.request

    class Resp:
        def __init__(self, payload):
            self.payload = payload

        def read(self):
            return json.dumps(self.payload).encode()

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake_urlopen(req, timeout=None):
        on_call(json.loads(req.data)["messages"][0]["content"])
        return Resp({"choices": [{"message": {"content":
                    "1. Real Opportunity Program https://org.example.org/p"}}],
                     "usage": {"total_tokens": 100}})

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)


QUERIES = [{"theme": f"t{i}", "query": f"query number {i}"} for i in range(3)]


def test_busy_search_stops_the_run(monkeypatch):
    from backend.app.discovery.groq_search import GroqSearchProvider
    slots = install(monkeypatch, search=SHORT)
    calls = []
    _patch_urlopen(monkeypatch, calls.append)
    svc = DiscoveryService(primary=GroqSearchProvider("k"))
    with slots.hold("search"):                       # another run holds the slot
        run = svc.discover_run(QUERIES)
    assert calls == []                               # no search attempted
    assert len(run.query_runs) == 1                  # later queries not attempted
    assert run.query_runs[0].status == "slot_busy"
    assert run.status == DiscoveryStatus.SEARCH_BUSY and run.slot_busy
    assert slots.free("search") == 1


def test_llm_busy_stops_the_chain_second_provider_never_called(monkeypatch):
    slots = install(monkeypatch, llm=SHORT)
    p1, p2 = FakeLLM("p1"), FakeLLM("p2")
    chain = LLMChain([p1, p2])
    with ExitStack() as stack:
        for _ in range(3):
            stack.enter_context(slots.hold("llm"))
        with pytest.raises(LLMBusyError):
            chain.complete([{"role": "user", "content": "x"}])
    assert p1.calls == 0 and p2.calls == 0
    assert slots.free("llm") == 3


def test_quota_still_raises_quota_exhausted_not_busy(monkeypatch):
    install(monkeypatch)
    chain = LLMChain([FakeLLM("p1", behavior="unavailable"),
                      FakeLLM("p2", behavior="rate_limited")], sleep_fn=lambda s: None)
    with pytest.raises(QuotaExhaustedError) as e:
        chain.complete([{"role": "user", "content": "x"}])
    assert not isinstance(e.value, SlotBusyError)


# --- fairness, clean state ----------------------------------------------------------------

def test_two_discovery_runs_interleave_their_searches(monkeypatch):
    from backend.app.discovery.groq_search import GroqSearchProvider
    install(monkeypatch)
    slot = limits.get_slots()._slots["search"]
    order = []

    def on_call(prompt):
        # runs while holding the search slot: wait until the other run is
        # queued for it (except for the very last search of the two runs)
        order.append("A" if "alpha" in prompt else "B")
        if len(order) < 6:
            _wait_queue(slot, 1)

    _patch_urlopen(monkeypatch, on_call)
    svc = DiscoveryService(primary=GroqSearchProvider("k"))
    qa = [{"theme": "a", "query": f"alpha {i}"} for i in range(3)]
    qb = [{"theme": "b", "query": f"beta {i}"} for i in range(3)]
    barrier = threading.Barrier(2)
    runs = {}

    def run(name, queries):
        def go():
            barrier.wait()
            runs[name] = svc.discover_run(queries)
        return go

    threads, errors = run_threads([run("A", qa), run("B", qb)])
    join(threads)
    assert not errors
    assert runs["A"].status == runs["B"].status == DiscoveryStatus.SUCCESS
    assert sorted(order) == ["A"] * 3 + ["B"] * 3
    # strict alternation: a run that just released can't barge ahead of the
    # one already waiting, so neither run starves the other
    assert all(order[i] != order[i + 1] for i in range(5))


def _wait_queue(slot, n):
    with slot._cond:
        assert slot._cond.wait_for(lambda: len(slot._queue) >= n, WAIT)


def test_slots_back_at_capacity_after_1000_mixed_calls():
    slots = Slots(wait_s={"llm": 0.02, "verify": 0.02, "search": 0.02})
    rng = random.Random(99)
    barrier = threading.Barrier(8)
    outcomes = []

    def worker(seed):
        r = random.Random(seed)
        barrier.wait()
        for _ in range(125):
            kind = r.choice(["ok", "raise", "return", "nested"])
            name = r.choice(["llm", "verify", "search"])
            try:
                if kind == "nested":
                    with slots.hold("verify"):
                        with slots.hold("llm"):
                            pass
                elif kind == "raise":
                    with slots.hold(name):
                        raise ValueError()
                else:
                    with slots.hold(name):
                        if kind == "return":
                            continue
            except (ValueError, SlotBusyError) as e:
                outcomes.append(type(e).__name__)

    threads = [threading.Thread(target=worker, args=(rng.random(),)) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(30)
    assert all(not t.is_alive() for t in threads)
    assert "ValueError" in outcomes
    for name, cap in slots.capacity.items():
        assert slots.free(name) == cap


# --- discovery response when the search slot is busy (§11.2.2.1) -------------------------

class BusySearch(FakeSearch):
    """Succeeds for the first ``ok_first`` queries, then the slot is busy."""

    def __init__(self, ok_first=0, errors_first=0):
        super().__init__()
        self.ok_first = ok_first
        self.errors_first = errors_first

    def discover(self, query, *, max_results=8):
        self.calls += 1
        if self.calls <= self.errors_first:
            raise RuntimeError("provider down")
        if self.calls <= self.errors_first + self.ok_first:
            return super().discover(query, max_results=max_results)
        raise SearchSlotBusyError()


class FakeOFY:
    name = "opportunities_for_youth"

    def __init__(self, behavior="ok"):
        self.behavior = behavior
        self.calls = 0

    def available(self):
        return self.behavior != "unavailable"

    def discover(self, query, *, max_results=8):
        self.calls += 1
        if self.behavior == "fail":
            raise RuntimeError("ofy down")
        cands = [] if self.behavior == "empty" else [OpportunityCandidate(
            name="Curated Lead", url="https://www.lse.ac.uk/apply",
            source="curated_source", discovered_via="opportunities_for_youth")]
        return DiscoveryResult(candidates=cands, live_search_used=False, provider=self.name)


def test_busy_with_fallback_keeps_curated_leads_labeled():
    fb = FakeOFY()
    run = DiscoveryService(primary=BusySearch(), fallback=fb).discover_run(
        QUERIES, fallback_query="q")
    assert run.status == DiscoveryStatus.SEARCH_BUSY and run.slot_busy
    assert fb.calls == 1 and run.fallback_used
    assert run.fallback_provider == "opportunities_for_youth"
    assert run.candidates and all(c.source == "curated_source" for c in run.candidates)


@pytest.mark.parametrize("behavior,reason", [("unavailable", "unavailable"),
                                             ("empty", "no leads"), ("fail", "fallback failed")])
def test_busy_without_fallback_leads(behavior, reason):
    run = DiscoveryService(primary=BusySearch(), fallback=FakeOFY(behavior)).discover_run(
        QUERIES, fallback_query="q")
    assert run.status == DiscoveryStatus.SEARCH_BUSY and run.slot_busy
    assert run.candidates == [] and run.fallback_used is False
    assert reason in run.degraded_reason
    no_fallback = DiscoveryService(primary=BusySearch(), fallback=None).discover_run(QUERIES)
    assert no_fallback.status == DiscoveryStatus.SEARCH_BUSY and no_fallback.candidates == []


def test_one_search_then_busy_is_partial_without_fallback():
    fb = FakeOFY()
    svc = DiscoveryService(primary=BusySearch(ok_first=1), fallback=fb)
    run = svc.discover_run(QUERIES, fallback_query="q")
    assert run.status == DiscoveryStatus.PARTIAL and run.slot_busy
    assert fb.calls == 0 and run.fallback_used is False
    assert run.candidates and all(c.source == "live_search" for c in run.candidates)
    assert [r.status for r in run.query_runs] == ["ok", "slot_busy"]


def test_provider_failure_alone_is_not_slot_busy():
    class Broken(FakeSearch):
        def discover(self, query, *, max_results=8):
            raise RuntimeError("boom")

    run = DiscoveryService(primary=Broken(), fallback=FakeOFY()).discover_run(
        QUERIES, fallback_query="q")
    assert run.status == DiscoveryStatus.FALLBACK_SUCCESS and run.slot_busy is False


def test_busy_never_counted_as_provider_error():
    run = DiscoveryService(primary=BusySearch(errors_first=1), fallback=None).discover_run(
        QUERIES)
    assert [r.status for r in run.query_runs] == ["provider_error", "slot_busy"]
    assert run.status == DiscoveryStatus.SEARCH_BUSY
    assert "1 provider error" in run.degraded_reason


def test_single_query_discover_treats_busy_as_degraded():
    res = DiscoveryService(primary=BusySearch()).discover("q")
    assert res.degraded and res.degradation_reason == "search slot busy"


# --- no slot taken (API level) ------------------------------------------------------------------

class CountingSlots(Slots):
    def __init__(self):
        super().__init__()
        self.holds = []

    @contextmanager
    def hold(self, name, wait_s=None):
        self.holds.append(name)
        with super().hold(name, wait_s):
            yield


def test_validation_failure_takes_no_slot(client, monkeypatch):
    slots = install(monkeypatch, CountingSlots())
    assert client.post("/api/profile", json={"profile": "not an object"}).status_code == 422
    assert client.post("/api/discover", json={}).status_code == 422
    assert client.post("/api/verify", json={"limit": "x"}).status_code == 422
    assert client.post("/api/advisor/chat", json={}).status_code == 422
    assert slots.holds == []


def test_exhausted_budget_precheck_takes_no_slot(client, monkeypatch):
    import backend.app.main as m
    from backend.app.discovery.groq_search import GroqSearchProvider
    from backend.tests.test_discovery_2b import FULL_SIG, make_analysis
    slots = install(monkeypatch, CountingSlots())
    calls = []
    _patch_urlopen(monkeypatch, calls.append)
    monkeypatch.setattr(m, "discovery", DiscoveryService(primary=GroqSearchProvider("k")))
    limits.get_search_budget().record(limits.get_search_budget().total)
    sid = client.post("/api/session").json()["session_id"]
    m.sessions.get(sid).data["profile_analysis"] = make_analysis(**FULL_SIG).model_dump(mode="json")
    r = client.post("/api/discover", json={"session_id": sid})
    assert r.status_code == 200 and r.json()["status"] == "budget_exhausted"
    assert slots.holds == [] and calls == []
