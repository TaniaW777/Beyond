"""Phase 2B S2 — the common error shape for new errors, the Retry-After header,
older HTTPException errors unchanged until B7, and CORS exposing Retry-After
(spec §8.1, §11.2)."""
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from backend.app import errors, limits
from backend.app.errors import ApiError
from backend.app.limits import FakeClock, Limiter

ORIGIN = "http://localhost:5173"


def mini_app():
    app = FastAPI()
    errors.install(app)

    @app.get("/limited")
    def limited():
        raise ApiError(429, "rate_limited", "You've reached the limit for this action.",
                       retryable=True, detail={"limit": "general", "scope": "ip"},
                       retry_after_s=42)

    @app.get("/plain")
    def plain():
        raise ApiError(400, "message_invalid", "bad")

    @app.get("/old")
    def old():
        raise HTTPException(404, "session not found (it may have expired)")

    return TestClient(app)


def test_api_error_shape_and_retry_after_header():
    r = mini_app().get("/limited")
    assert r.status_code == 429
    assert r.json() == {"error": {"code": "rate_limited",
                                  "message": "You've reached the limit for this action.",
                                  "retryable": True,
                                  "detail": {"limit": "general", "scope": "ip"}}}
    assert r.headers["Retry-After"] == "42"


def test_api_error_without_wait_has_no_retry_after():
    r = mini_app().get("/plain")
    assert r.status_code == 400
    assert r.json() == {"error": {"code": "message_invalid", "message": "bad",
                                  "retryable": False, "detail": {}}}
    assert "Retry-After" not in r.headers


def test_busy_error_helper():
    e = errors.busy_error("llm", 15)
    assert (e.status, e.code, e.retryable, e.detail, e.retry_after_s) == \
        (429, "busy", True, {"slot": "llm"}, 15)


def test_older_http_exceptions_keep_detail_shape(client):
    """S2 kept the older {"detail"} shape until B7. B7 (spec 8.1) converts
    every HTTPException and validation error to the common envelope; the name
    is kept so the test ID stays stable."""
    assert mini_app().get("/old").json() == {"error": {
        "code": "not_found", "message": "session not found (it may have expired)",
        "retryable": False, "detail": {}}}
    r = client.get("/api/session/does-not-exist/analysis")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "session_not_found"
    r = client.post("/api/discover", json={})
    assert r.status_code == 422 and "detail" not in r.json()
    err = r.json()["error"]
    assert err["code"] == "validation_error" and err["retryable"] is False
    assert err["detail"]["fields"] == {"session_id": "Field required"}
    r = client.get("/no-such-route")                     # FastAPI's own 404
    assert r.status_code == 404 and r.json()["error"]["code"] == "not_found"


def test_cors_exposes_retry_after_on_a_real_cross_origin_429(client, monkeypatch):
    lim = Limiter(clock=FakeClock(1_000.0))
    monkeypatch.setattr(limits, "_limiter", lim)
    # a preflight is answered by CORSMiddleware and never reaches the limiter
    pre = client.options("/api/session", headers={
        "Origin": ORIGIN, "Access-Control-Request-Method": "POST"})
    assert pre.status_code == 200
    assert len(lim.snapshot().ip_store) == 0
    for _ in range(10):
        assert client.post("/api/session", headers={"Origin": ORIGIN}).status_code == 201
    r = client.post("/api/session", headers={"Origin": ORIGIN})
    assert r.status_code == 429 and r.json()["error"]["code"] == "rate_limited"
    assert r.headers["access-control-allow-origin"] == ORIGIN
    exposed = [h.strip().lower() for h in r.headers["access-control-expose-headers"].split(",")]
    assert "retry-after" in exposed
    assert int(r.headers["Retry-After"]) == 3600
