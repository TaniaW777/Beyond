"""LLM provider abstraction.

The application talks ONLY to LLMProvider / LLMChain. Provider-specific code
lives solely inside the provider classes (currently: GroqProvider). Adding
Cloudflare or OpenRouter later means adding one class and one chain entry —
no application changes.
"""
from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional

from .. import limits
from ..schemas import utcnow


class LLMError(Exception):
    """Base class for provider failures."""


class RateLimitError(LLMError):
    """Provider is throttling us (HTTP 429). Try the next provider in the chain,
    or retry later. Never fatal to the request until the whole chain is exhausted."""


class ProviderUnavailableError(LLMError):
    """Provider failed unexpectedly (network, 5xx). Try the next provider."""


class AuthError(LLMError):
    """Permanent authentication/configuration failure (HTTP 401/403). The
    shared credential is invalid — retrying other providers on the SAME
    credential is pointless, so the chain fails fast. Never exposes the key."""


class QuotaExhaustedError(LLMError):
    """The ENTIRE chain is exhausted (all providers rate-limited or unavailable).
    The only honest response is the explicit 'capacity exhausted' state."""


@dataclass
class LLMResponse:
    content: str
    provider: str          # provider name that actually answered
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_s: float = 0.0
    json_mode: bool = False
    error_trail: list[str] = field(default_factory=list)  # why earlier providers failed (no secrets)


class LLMProvider(ABC):
    """One provider:model endpoint implementing chat completion."""

    name: str = "abstract"

    @abstractmethod
    def complete(self, messages: list[dict], *, temperature: float = 0.3,
                 max_tokens: int = 2000, json_mode: bool = False) -> LLMResponse:
        ...

    @abstractmethod
    def available(self) -> bool:
        """False when the provider is not configured (missing key, disabled)."""


# bounded exponential backoff for retryable transient failures
# sequence: 1s, 2s (max 4s); strictly at most 2 retries per provider per request
RETRY_DELAYS_S = (1.0, 2.0)
MAX_RETRY_DELAY_S = 4.0


class LLMChain:
    """Tries providers in order. Retryable transient failures (429/rate limit,
    transport/timeout) are retried on the SAME provider with bounded
    exponential backoff (1s, 2s) before falling through to the next provider.
    Non-retryable failures (AuthError, programming errors, persistent
    malformed output after retries) are never retried indefinitely. If every
    provider fails, raises QuotaExhaustedError with the full trail."""

    def __init__(self, providers: list[LLMProvider],
                 sleep_fn=None):
        if not providers:
            raise ValueError("LLMChain needs at least one provider")
        self.providers = providers
        # injectable for deterministic tests (never actually sleeps there)
        self._sleep = sleep_fn if sleep_fn is not None else time.sleep

    def _attempt_with_backoff(self, p: LLMProvider, messages, *, temperature,
                              max_tokens, json_mode) -> tuple[LLMResponse | None, str | None]:
        """One provider with bounded retry. Returns (response, failure_desc);
        failure_desc includes the attempt count for the trail."""
        last_err = None
        for attempt in range(len(RETRY_DELAYS_S) + 1):
            try:
                # S2: the llm slot covers exactly one model request (one
                # attempt); the backoff sleep below runs outside it. A busy
                # slot raises LLMBusyError, which is not an LLMError: it ends
                # the operation (no retry, no other provider).
                with limits.get_slots().hold("llm"):
                    return p.complete(messages, temperature=temperature,
                                      max_tokens=max_tokens, json_mode=json_mode), None
            except (RateLimitError, ProviderUnavailableError) as e:
                last_err = f"{type(e).__name__}"
                if attempt < len(RETRY_DELAYS_S):
                    self._sleep(min(RETRY_DELAYS_S[attempt], MAX_RETRY_DELAY_S))
                    continue
        return None, f"{last_err} x{len(RETRY_DELAYS_S) + 1} attempts"

    def complete(self, messages: list[dict], *, temperature: float = 0.3,
                 max_tokens: int = 2000, json_mode: bool = False,
                 exclude: set[str] | None = None) -> LLMResponse:
        trail: list[str] = []
        for p in self.providers:
            if exclude and p.name in exclude:
                continue
            if not p.available():
                trail.append(f"{p.name}: not configured")
                continue
            try:
                resp, failure = self._attempt_with_backoff(
                    p, messages, temperature=temperature, max_tokens=max_tokens,
                    json_mode=json_mode)
            except AuthError as e:
                # permanent credential failure: fail fast, do not retry the
                # same credential on other providers (and never retry it here)
                raise QuotaExhaustedError(
                    f"Authentication/configuration failure at {p.name} "
                    f"(credential invalid or unauthorized); failing fast "
                    f"without retrying other providers. "
                    f"Trail: {'; '.join(trail) if trail else 'first provider'}"
                ) from e
            if resp is not None:
                resp.error_trail = trail
                return resp
            trail.append(f"{p.name}: {failure}")
            continue
        raise QuotaExhaustedError(
            "All LLM providers exhausted: " + ("; ".join(trail) or "no providers")
        )

    def status(self) -> list[dict]:
        """Safe description of the chain for the API — no keys, no secrets."""
        return [{"provider": p.name, "available": p.available()} for p in self.providers]
