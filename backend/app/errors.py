"""Phase 2B — the common error shape (spec §8.1).

Every error is returned as ``{"error": {"code", "message", "retryable",
"detail"}}``, with a ``Retry-After`` header when a wait time applies.
S2 introduced ``ApiError``; B7 converted every remaining HTTPException and
request-validation error, ending the S2-to-B7 two-shape period.
"""
from __future__ import annotations

from typing import Any, Optional

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, *,
                 retryable: bool = False, detail: Optional[dict[str, Any]] = None,
                 retry_after_s: Optional[int] = None):
        super().__init__(f"{status} {code}: {message}")
        self.status = status
        self.code = code
        self.message = message
        self.retryable = retryable
        self.detail = detail or {}
        self.retry_after_s = retry_after_s


async def api_error_handler(request: Request, exc: ApiError) -> JSONResponse:
    headers = {}
    if exc.retry_after_s is not None:
        headers["Retry-After"] = str(int(exc.retry_after_s))
    return JSONResponse(
        status_code=exc.status,
        content={"error": {"code": exc.code, "message": exc.message,
                           "retryable": exc.retryable, "detail": exc.detail}},
        headers=headers)


async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """B7: any remaining HTTPException (FastAPI's own 404/405, for example)
    uses the same envelope."""
    message = exc.detail if isinstance(exc.detail, str) else "The request failed."
    code = {404: "not_found", 405: "method_not_allowed"}.get(exc.status_code, "http_error")
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": code, "message": message,
                           "retryable": exc.status_code >= 500, "detail": {}}},
        headers=getattr(exc, "headers", None))


async def validation_error_handler(request: Request,
                                   exc: RequestValidationError) -> JSONResponse:
    """B7 (spec 8.1): request validation -> 422 validation_error with
    detail.fields = {field: message}. Field names drop the "body" prefix."""
    fields: dict[str, str] = {}
    for err in exc.errors():
        name = ".".join(str(p) for p in err.get("loc", ()) if p != "body") or "body"
        fields.setdefault(name, str(err.get("msg", "invalid value")))
    return JSONResponse(
        status_code=422,
        content={"error": {"code": "validation_error",
                           "message": "Some of the information sent isn't valid.",
                           "retryable": False, "detail": {"fields": fields}}})


def install(app: FastAPI) -> None:
    app.add_exception_handler(ApiError, api_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)


# --- helpers for the §8.1 codes (B7) ----------------------------------------------

def session_not_found() -> ApiError:
    return ApiError(404, "session_not_found",
                    "Your previous session is no longer available. It may have expired "
                    "after an hour without activity, or the service restarted.")


def not_found(message: str) -> ApiError:
    return ApiError(404, "not_found", message)


def prerequisite_missing(message: str, missing_step: str) -> ApiError:
    return ApiError(400, "prerequisite_missing", message,
                    detail={"missing_step": missing_step})


def unknown_ids(message: str, ids) -> ApiError:
    return ApiError(400, "unknown_ids", message, detail={"ids": sorted(ids)})


def message_invalid(message: str) -> ApiError:
    return ApiError(400, "message_invalid", message)


def busy_error(slot: str, retry_after_s: int) -> ApiError:
    """429 busy: an llm or verify concurrency slot wasn't available in time."""
    return ApiError(429, "busy",
                    f"Beyond is busy right now. Please try again in {retry_after_s} seconds.",
                    retryable=True, detail={"slot": slot}, retry_after_s=retry_after_s)
