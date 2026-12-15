"""Unit tests for DQ3: Provider error handling, bounded 429 retry, and per-query instrumentation.

Covers:
- Accurate error classification: 400, 401, 403, 404, 429, 5xx, connection error, timeout, response error.
- One failed query followed by a successful query (fault isolation).
- Correct run status after partial success (PARTIAL).
- Bounded 429 retry: attempted exactly once when eligible (requested wait <= 10s).
- No retry when ineligible (wait > 10s, no wait specified, 400, 401, 404).
- One bounded retry after 2 s on retryable 5xx, and no retry past the run budget.
- Retry time bounded correctly (cumulative wait exceeding 20s budget prevents retry).
- Per-query instrumentation: index, objective_id, outcome, http_status, error_category, duration, tokens.
- No sensitive information in records/logs.
"""
import io
import json
import urllib.error
from unittest.mock import MagicMock, patch

import pytest

from backend.app.discovery.base import (
    DiscoveryRunResult,
    DiscoveryService,
    ProviderAuthError,
    ProviderBadRequestError,
    ProviderConnectionError,
    ProviderNotFoundError,
    ProviderRateLimitError,
    ProviderResponseError,
    ProviderServerError,
    ProviderTimeoutError,
    QueryRun,
)
from backend.app.discovery.groq_search import GroqSearchProvider
from backend.app.schemas import DiscoveryStatus, OpportunityCandidate


def _make_http_error(code: int, msg: str = "error", headers: dict | None = None, body: bytes = b"") -> urllib.error.HTTPError:
    fp = io.BytesIO(body)
    hdrs = MagicMock()
    hdrs.get = lambda k, d=None: (headers or {}).get(k, d)
    return urllib.error.HTTPError(
        url="https://api.groq.com",
        code=code,
        msg=msg,
        hdrs=hdrs,
        fp=fp,
    )


# --- Error Classification Tests ---

def test_classify_http_400():
    provider = GroqSearchProvider("test_key")
    err = _make_http_error(400, "Bad Request")
    with pytest.raises(ProviderBadRequestError) as exc_info:
        provider._classify_http_error(err)
    assert exc_info.value.http_status == 400
    assert exc_info.value.error_category == "bad_request"


def test_classify_http_401_403():
    provider = GroqSearchProvider("test_key")
    for code in (401, 403):
        err = _make_http_error(code, "Unauthorized")
        with pytest.raises(ProviderAuthError) as exc_info:
            provider._classify_http_error(err)
        assert exc_info.value.http_status == code
        assert exc_info.value.error_category == "auth_error"


def test_classify_http_404():
    provider = GroqSearchProvider("test_key")
    err = _make_http_error(404, "Not Found")
    with pytest.raises(ProviderNotFoundError) as exc_info:
        provider._classify_http_error(err)
    assert exc_info.value.http_status == 404
    assert exc_info.value.error_category == "not_found"


def test_classify_http_429():
    provider = GroqSearchProvider("test_key")
    err = _make_http_error(429, "Rate Limited")
    with pytest.raises(ProviderRateLimitError) as exc_info:
        provider._classify_http_error(err)
    assert exc_info.value.http_status == 429
    assert exc_info.value.error_category == "rate_limited"


def test_classify_http_5xx():
    provider = GroqSearchProvider("test_key")
    for code in (500, 502, 503, 504):
        err = _make_http_error(code, "Server Error")
        with pytest.raises(ProviderServerError) as exc_info:
            provider._classify_http_error(err)
        assert exc_info.value.http_status == code
        assert exc_info.value.error_category == "server_error"


def test_classify_connection_and_timeout_errors():
    provider = GroqSearchProvider("test_key")
    # Timeout
    timeout_err = urllib.error.URLError("connection timed out")
    with pytest.raises(ProviderTimeoutError) as exc_info:
        provider._classify_url_error(timeout_err)
    assert exc_info.value.error_category == "timeout"

    # Connection refused
    conn_err = urllib.error.URLError("connection refused")
    with pytest.raises(ProviderConnectionError) as exc_info:
        provider._classify_url_error(conn_err)
    assert exc_info.value.error_category == "connection_error"


# --- Bounded 429 Retry Tests ---

def test_retry_attempted_once_when_eligible():
    provider = GroqSearchProvider("test_key")
    err_429 = _make_http_error(429, "Rate limit", headers={"Retry-After": "1.5"})
    success_data = {
        "choices": [{"message": {"content": "1. **Oxford Scholarship**: https://ox.ac.uk"}}],
        "usage": {"total_tokens": 150},
    }

    call_count = 0

    def mock_exec(req, timeout=240):
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            raise err_429
        return success_data

    with patch.object(provider, "_execute_request", side_effect=mock_exec):
        with patch("time.sleep") as mock_sleep:
            res = provider.discover("test query")
            assert call_count == 2
            mock_sleep.assert_called_once_with(1.5)
            assert provider.last_retry_count == 1
            assert provider.total_retry_time_s == 1.5
            assert len(res.candidates) >= 1


def test_no_retry_when_wait_exceeds_10s():
    provider = GroqSearchProvider("test_key")
    err_429 = _make_http_error(429, "Rate limit", headers={"Retry-After": "15.0"})

    call_count = 0

    def mock_exec(req, timeout=240):
        nonlocal call_count
        call_count += 1
        raise err_429

    with patch.object(provider, "_execute_request", side_effect=mock_exec):
        with patch("time.sleep") as mock_sleep:
            with pytest.raises(ProviderRateLimitError):
                provider.discover("test query")
            assert call_count == 1
            mock_sleep.assert_not_called()
            assert provider.last_retry_count == 0


def test_no_retry_when_no_wait_specified():
    provider = GroqSearchProvider("test_key")
    err_429 = _make_http_error(429, "Rate limit", headers={})

    call_count = 0

    def mock_exec(req, timeout=240):
        nonlocal call_count
        call_count += 1
        raise err_429

    with patch.object(provider, "_execute_request", side_effect=mock_exec):
        with patch("time.sleep") as mock_sleep:
            with pytest.raises(ProviderRateLimitError):
                provider.discover("test query")
            assert call_count == 1
            mock_sleep.assert_not_called()


def test_no_retry_on_permanent_errors():
    provider = GroqSearchProvider("test_key")
    for code in (400, 401, 403, 404, 413, 422):
        err = _make_http_error(code, "Error", headers={"Retry-After": "1.0"})
        with patch.object(provider, "_execute_request", side_effect=err):
            with patch("time.sleep") as mock_sleep:
                with pytest.raises(Exception):
                    provider.discover("test query")
                mock_sleep.assert_not_called()


def test_server_error_is_retried_once_after_two_seconds():
    provider = GroqSearchProvider("test_key")
    err = _make_http_error(503, "Service Unavailable")
    ok = {"choices": [{"message": {"content": "[]"}}], "usage": {"total_tokens": 10}}
    with patch.object(provider, "_execute_request", side_effect=[err, ok]) as execute:
        with patch("time.sleep") as sleep:
            result = provider.discover("test query")
    assert execute.call_count == 2
    sleep.assert_called_once_with(2.0)
    assert provider.last_retry_count == 1
    assert result.tokens_spent == 10


def test_server_error_retry_stops_after_one_attempt():
    provider = GroqSearchProvider("test_key")
    err = _make_http_error(503, "Service Unavailable")
    with patch.object(provider, "_execute_request", side_effect=[err, err]) as execute:
        with patch("time.sleep") as sleep:
            with pytest.raises(ProviderServerError):
                provider.discover("test query")
    assert execute.call_count == 2
    sleep.assert_called_once_with(2.0)


def test_server_error_is_not_retried_past_run_budget():
    provider = GroqSearchProvider("test_key")
    provider.total_retry_time_s = 19.5   # less than the 2 s retry left
    err = _make_http_error(503, "Service Unavailable")
    with patch.object(provider, "_execute_request", side_effect=err) as execute:
        with patch("time.sleep") as sleep:
            with pytest.raises(ProviderServerError):
                provider.discover("test query")
    assert execute.call_count == 1
    sleep.assert_not_called()


def test_cumulative_retry_budget_exceeded():
    provider = GroqSearchProvider("test_key", max_total_retry_time_s=20.0)
    provider.total_retry_time_s = 18.0  # Only 2.0s left in budget
    err_429 = _make_http_error(429, "Rate limit", headers={"Retry-After": "5.0"})

    with patch.object(provider, "_execute_request", side_effect=err_429):
        with patch("time.sleep") as mock_sleep:
            with pytest.raises(ProviderRateLimitError):
                provider.discover("test query")
            mock_sleep.assert_not_called()


# --- Fault Isolation & Multi-Query Execution Tests ---

class MockFailingProvider:
    name = "mock_failing"

    def __init__(self, failure_on_index: int, error_to_raise: Exception):
        self.failure_on_index = failure_on_index
        self.error_to_raise = error_to_raise
        self.calls = 0

    def available(self) -> bool:
        return True

    def discover(self, query: str, *, max_results: int = 8):
        current_idx = self.calls
        self.calls += 1
        if current_idx == self.failure_on_index:
            raise self.error_to_raise
        cand = OpportunityCandidate(
            name=f"Opportunity {current_idx}",
            url=f"https://example.org/opp{current_idx}",
            source="live_search",
            discovered_via=self.name,
        )
        return MagicMock(candidates=[cand], tokens_spent=100)


def test_one_failed_query_followed_by_successful_query_yields_partial():
    # Query 0 fails with 500, Query 1 succeeds
    provider = MockFailingProvider(failure_on_index=0, error_to_raise=ProviderServerError("500 internal server error"))
    svc = DiscoveryService(primary=provider)
    queries = [
        {"theme": "t1", "query": "q1", "objective_id": "o1"},
        {"theme": "t2", "query": "q2", "objective_id": "o2"},
    ]

    result = svc.discover_run(queries)
    assert result.status == DiscoveryStatus.PARTIAL
    assert len(result.query_runs) == 2

    # Query 0 instrumentation
    r0 = result.query_runs[0]
    assert r0.status == "provider_error"
    assert r0.outcome == "error"
    assert r0.http_status == 500
    assert r0.error_category == "server_error"
    assert r0.objective_id == "o1"
    assert r0.query_index == 0

    # Query 1 instrumentation
    r1 = result.query_runs[1]
    assert r1.status == "ok"
    assert r1.outcome == "success"
    assert r1.http_status == 200
    assert r1.candidates == 1
    assert r1.objective_id == "o2"
    assert r1.query_index == 1
    assert len(result.candidates) == 1


def test_rate_limited_query_yields_partial_status_after_prior_success():
    # Query 0 succeeds, Query 1 429s -> overall status is PARTIAL
    provider = MockFailingProvider(failure_on_index=1, error_to_raise=ProviderRateLimitError("429 rate limit"))
    svc = DiscoveryService(primary=provider)
    queries = [
        {"theme": "t1", "query": "q1"},
        {"theme": "t2", "query": "q2"},
    ]

    result = svc.discover_run(queries)
    assert result.status == DiscoveryStatus.PARTIAL
    assert result.query_runs[0].status == "ok"
    assert result.query_runs[1].status == "quota_exhausted"
    assert result.query_runs[1].error_category == "rate_limited"
    assert len(result.candidates) == 1


def test_no_sensitive_information_in_query_run():
    # Verify no API keys, secrets, or session data leak into instrumentation
    secret_key = "gsk_secret1234567890abcdef"
    provider = MockFailingProvider(failure_on_index=0, error_to_raise=ProviderAuthError(f"invalid key: {secret_key}"))
    svc = DiscoveryService(primary=provider)
    queries = [{"theme": "theme1", "query": "safe public query"}]

    result = svc.discover_run(queries)
    run_dict = result.query_runs[0].to_dict()
    # Confirm fields exist
    assert "query_index" in run_dict
    assert "outcome" in run_dict
    # Confirm query text is stored safely
    assert run_dict["query"] == "safe public query"
    # Ensure no leaked credentials in serialized dictionary
    dict_str = json.dumps(run_dict)
    assert secret_key not in dict_str


# --- DQ3 acceptance criteria: skips, auth stop, safe logging ---------------------------

def test_remaining_queries_are_marked_skipped_rate_limited():
    provider = MockFailingProvider(
        failure_on_index=0,
        error_to_raise=ProviderRateLimitError("429 rate limit"),
    )
    svc = DiscoveryService(primary=provider)
    queries = [
        {"theme": "t0", "query": "q0", "objective_id": "o0"},
        {"theme": "t1", "query": "q1", "objective_id": "o1"},
        {"theme": "t2", "query": "q2", "objective_id": "o2"},
    ]

    result = svc.discover_run(queries)

    assert provider.calls == 1                    # later queries never reached the provider
    assert result.status == DiscoveryStatus.BUDGET_EXHAUSTED
    assert [r.status for r in result.query_runs] == [
        "quota_exhausted", "skipped_rate_limited", "skipped_rate_limited"]
    for skipped in result.query_runs[1:]:
        assert skipped.outcome == "skipped_rate_limited"
        assert skipped.error_category == "rate_limited"
        assert skipped.http_status is None
    assert [r.query_index for r in result.query_runs] == [0, 1, 2]
    assert [r.objective_id for r in result.query_runs] == ["o0", "o1", "o2"]


def test_auth_error_stops_provider_and_preserves_safe_category():
    secret = "gsk_secret-auth-token"
    provider = MockFailingProvider(
        failure_on_index=0,
        error_to_raise=ProviderAuthError(f"invalid key: {secret}"),
    )
    svc = DiscoveryService(primary=provider)
    queries = [{"theme": f"t{i}", "query": f"q{i}"} for i in range(3)]

    result = svc.discover_run(queries)

    assert provider.calls == 1
    assert result.status == DiscoveryStatus.PROVIDER_UNAVAILABLE
    assert len(result.query_runs) == 1
    assert result.query_runs[0].error_category == "auth_error"
    assert result.query_runs[0].status == "provider_error"
    assert secret not in json.dumps([r.to_dict() for r in result.query_runs])


def test_per_query_info_log_contains_no_query_text_or_secrets(caplog):
    import logging

    secret = "gsk_secret-log-token"
    provider = MockFailingProvider(
        failure_on_index=0,
        error_to_raise=ProviderRateLimitError(f"429 rate limit {secret}"),
    )
    svc = DiscoveryService(primary=provider)
    queries = [{"theme": "scholarship", "query": "private query text", "objective_id": "o1"}]

    with caplog.at_level(logging.INFO, logger="backend.app.discovery.base"):
        svc.discover_run(queries, generation=7)

    lines = [r.getMessage() for r in caplog.records
             if r.name == "backend.app.discovery.base" and "dq3_query" in r.message]
    assert len(lines) == 1
    line = lines[0]
    assert "generation=7" in line
    assert "query_index=0" in line
    assert "status=quota_exhausted" in line
    assert "category=rate_limited" in line
    assert "private query text" not in line
    assert secret not in line
    assert "Authorization" not in line


def test_per_query_info_log_records_success_counts(caplog):
    import logging

    provider = MockFailingProvider(failure_on_index=-1, error_to_raise=RuntimeError("unused"))
    svc = DiscoveryService(primary=provider)

    with caplog.at_level(logging.INFO, logger="backend.app.discovery.base"):
        result = svc.discover_run([{"theme": "funding", "query": "public query"}], generation=3)

    lines = [r.getMessage() for r in caplog.records
             if r.name == "backend.app.discovery.base" and "dq3_query" in r.message]
    assert len(lines) == 1
    assert "status=ok" in lines[0]
    assert "candidates=1" in lines[0]
    assert "tokens=100" in lines[0]
    assert "duration_ms=" in lines[0]
    assert result.query_runs[0].status == "ok"


def test_timeout_network_and_bad_request_errors_continue_to_next_query():
    for error in (ProviderTimeoutError("timeout"), ProviderConnectionError("network"),
                  ProviderBadRequestError("bad request")):
        provider = MockFailingProvider(failure_on_index=0, error_to_raise=error)
        result = DiscoveryService(primary=provider).discover_run([
            {"theme": "t0", "query": "q0"},
            {"theme": "t1", "query": "q1"},
        ])
        assert result.status == DiscoveryStatus.PARTIAL
        assert result.query_runs[0].status == "provider_error"
        assert result.query_runs[1].status == "ok"
        assert len(result.candidates) == 1


def test_objective_ids_are_attributed_when_provider_does_not_supply_them():
    provider = MockFailingProvider(failure_on_index=-1, error_to_raise=RuntimeError("unused"))
    svc = DiscoveryService(primary=provider)

    result = svc.discover_run([
        {"theme": "scholarship:funded", "query": "public query", "objective_id": "o7"}
    ])

    candidate = result.candidates[0]
    assert candidate.objective_ids == ["o7"]
    assert candidate.found_in_queries == ["scholarship:funded"]
    assert result.query_runs[0].objective_id == "o7"


# --- HTTP 400 safe structured diagnostics & HTTP 429 compound duration / wait observability ---


def test_http_400_structured_tool_execution_logged_safely_without_retry(caplog):
    import logging

    provider = GroqSearchProvider("gsk_secret_should_never_log")
    err_body = json.dumps({
        "error": {
            "message": "sensitive user query text leaked in message",
            "type": "invalid_request_error",
            "code": "tool_use_failed",
            "failed_generation": "raw sensitive tool call",
        }
    }).encode("utf-8")
    err_400 = _make_http_error(400, "Bad Request", body=err_body)

    with caplog.at_level(logging.WARNING, logger="backend.app.discovery.groq_search"):
        with patch.object(provider, "_execute_request", side_effect=err_400) as mock_exec:
            with patch("time.sleep") as mock_sleep:
                with pytest.raises(ProviderBadRequestError) as exc_info:
                    provider.discover("my secret private query")

    assert mock_exec.call_count == 1
    mock_sleep.assert_not_called()
    assert exc_info.value.http_status == 400
    assert exc_info.value.error_category == "bad_request"
    assert exc_info.value.failure_kind == "tool_execution"
    assert exc_info.value.error_type == "invalid_request_error"
    assert exc_info.value.error_code == "tool_use_failed"
    assert provider.last_bad_request_info["kind"] == "tool_execution"
    assert provider.last_bad_request_info["error_type"] == "invalid_request_error"
    assert provider.last_bad_request_info["error_code"] == "tool_use_failed"
    assert provider.last_bad_request_info["has_json"] is True
    assert provider.last_bad_request_info["has_failed_generation"] is True

    log_blob = "\n".join(r.getMessage() for r in caplog.records)
    assert "kind=tool_execution" in log_blob
    assert "type=invalid_request_error" in log_blob
    assert "code=tool_use_failed" in log_blob
    assert "sensitive user query text" not in log_blob
    assert "raw sensitive tool call" not in log_blob
    assert "my secret private query" not in log_blob
    assert "gsk_secret_should_never_log" not in log_blob


def test_http_400_schema_validation_malformed_and_missing_fields(caplog):
    import logging

    provider = GroqSearchProvider("gsk_secret_key")

    # 1. Schema validation error
    schema_body = json.dumps({
        "error": {
            "message": "raw schema error detail",
            "type": "invalid_request_error",
            "code": "json_validate_failed",
        }
    }).encode("utf-8")
    err_schema = _make_http_error(400, "Bad Request", body=schema_body)
    with patch.object(provider, "_execute_request", side_effect=err_schema):
        with pytest.raises(ProviderBadRequestError) as exc_schema:
            provider.discover("q")
    assert exc_schema.value.failure_kind == "schema_validation"
    assert exc_schema.value.error_code == "json_validate_failed"
    assert "raw schema error detail" not in str(exc_schema.value)

    # 2. Malformed JSON body
    err_malformed = _make_http_error(400, "Bad Request", body=b"{not-valid-json raw-secret-query")
    with caplog.at_level(logging.WARNING, logger="backend.app.discovery.groq_search"):
        with patch.object(provider, "_execute_request", side_effect=err_malformed):
            with pytest.raises(ProviderBadRequestError) as exc_malformed:
                provider.discover("q")
    assert exc_malformed.value.failure_kind == "bad_request"
    assert exc_malformed.value.error_type is None
    assert exc_malformed.value.error_code is None
    assert "raw-secret-query" not in "\n".join(r.getMessage() for r in caplog.records)

    # 3. Valid JSON with missing error fields
    err_empty_json = _make_http_error(400, "Bad Request", body=b"{}")
    with patch.object(provider, "_execute_request", side_effect=err_empty_json):
        with pytest.raises(ProviderBadRequestError) as exc_empty:
            provider.discover("q")
    assert exc_empty.value.failure_kind == "bad_request"
    assert exc_empty.value.error_type is None


@pytest.mark.parametrize(
    ("header_val", "expected_seconds"),
    [
        ("12", 12.0),
        ("3.5", 3.5),
        ("15s", 15.0),
        ("250ms", 0.25),
        ("1m12s", 72.0),
        ("1m 12.5s", 72.5),
        ("1h2m3.5s", 3723.5),
        ("", None),
        ("soon", None),
        ("invalid1m", None),
    ],
)
def test_parse_retry_wait_numeric_compound_and_malformed(header_val, expected_seconds):
    provider = GroqSearchProvider("test_key")
    err = _make_http_error(429, "Rate Limited", headers={"x-ratelimit-reset-requests": header_val})
    assert provider._parse_retry_wait(err) == expected_seconds


def test_parse_retry_wait_compound_from_body_and_missing():
    provider = GroqSearchProvider("test_key")
    err_body = _make_http_error(
        429,
        "Rate Limited",
        headers={},
        body=b'{"error":{"message":"Please try again in 1m12s."}}',
    )
    assert provider._parse_retry_wait(err_body) == 72.0

    err_missing = _make_http_error(429, "Rate Limited", headers={}, body=b"")
    assert provider._parse_retry_wait(err_missing) is None


def test_http_429_above_threshold_compound_wait_is_recorded_without_retry(caplog):
    import logging

    provider = GroqSearchProvider("gsk_secret_token")
    err_429 = _make_http_error(
        429,
        "Too Many Requests",
        headers={
            "x-ratelimit-reset-tokens": "1m12s",
            "x-ratelimit-remaining-requests": "28",
            "x-ratelimit-remaining-tokens": "120",
            "Authorization": "Bearer gsk_secret_token",
        },
        body=b"secret rate limit raw body should never log",
    )

    with caplog.at_level(logging.WARNING, logger="backend.app.discovery.groq_search"):
        with patch.object(provider, "_execute_request", side_effect=err_429) as mock_exec:
            with patch("time.sleep") as mock_sleep:
                svc = DiscoveryService(primary=provider)
                result = svc.discover_run([{"theme": "degree:funded", "query": "public", "objective_id": "o1"}])

    assert mock_exec.call_count == 1
    mock_sleep.assert_not_called()
    assert provider.last_retry_count == 0
    assert provider.last_retry_after_s == 72.0
    assert provider.last_rate_limit_info == {
        "requested_wait_s": 72.0,
        "will_retry": False,
        "remaining_requests": 28,
        "remaining_tokens": 120,
        "limit_requests": None,
        "limit_tokens": None,
    }
    assert result.query_runs[0].error_category == "rate_limited"
    assert result.query_runs[0].retry_after_s == 72

    log_blob = "\n".join(r.getMessage() for r in caplog.records)
    assert "wait_s=72.0" in log_blob
    assert "will_retry=False" in log_blob
    assert "gsk_secret_token" not in log_blob
    assert "secret rate limit raw body" not in log_blob


def test_http_400_after_429_retry_classifies_failed_gen_gzip_and_html_safely(caplog):
    import gzip
    import logging

    provider = GroqSearchProvider("gsk_secret_key")

    # 1. 429 (wait 8s) -> sleep -> gzipped JSON 400 with failed_generation but no error.code
    err_429 = _make_http_error(
        429,
        "Too Many Requests",
        headers={"Retry-After": "8", "x-ratelimit-remaining-tokens": "48"},
    )
    gz_body = gzip.compress(json.dumps({
        "error": {
            "message": "Failed to call a function. private query detail",
            "failed_generation": "secret tool args",
        }
    }).encode("utf-8"))
    err_400_gz = _make_http_error(
        400,
        "Bad Request",
        headers={"Content-Type": "application/json; charset=utf-8", "Content-Encoding": "gzip"},
        body=gz_body,
    )

    with caplog.at_level(logging.WARNING, logger="backend.app.discovery.groq_search"):
        with patch.object(provider, "_execute_request", side_effect=[err_429, err_400_gz]) as mock_exec:
            with patch("time.sleep") as mock_sleep:
                svc = DiscoveryService(primary=provider)
                res = svc.discover_run([{"theme": "internship:direct", "query": "private internship query", "objective_id": "o2"}])

    assert mock_exec.call_count == 2
    mock_sleep.assert_called_once_with(8.0)
    assert res.query_runs[0].http_status == 400
    assert res.query_runs[0].attempts == 2
    assert res.query_runs[0].retry_after_s == 8
    assert provider.last_bad_request_info["kind"] == "tool_execution"
    assert provider.last_bad_request_info["has_failed_generation"] is True
    assert provider.last_bad_request_info["has_json"] is True

    # 2. Non-JSON HTML 400 (e.g. proxy/edge block) reports content type safely without logging HTML
    err_html = _make_http_error(
        400,
        "Bad Request",
        headers={"Content-Type": "text/html"},
        body=b"<html><body>Direct IP access is not allowed private-secret</body></html>",
    )
    with patch.object(provider, "_execute_request", side_effect=err_html):
        with pytest.raises(ProviderBadRequestError) as exc_html:
            provider.discover("q")
    assert exc_html.value.failure_kind == "bad_request"
    assert provider.last_bad_request_info["has_json"] is False
    assert provider.last_bad_request_info["content_type"] == "text_html"

    log_blob = "\n".join(r.getMessage() for r in caplog.records)
    assert "private query detail" not in log_blob
    assert "secret tool args" not in log_blob
    assert "private-secret" not in log_blob
    assert "gsk_secret_key" not in log_blob
