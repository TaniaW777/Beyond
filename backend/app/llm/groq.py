"""Groq LLM provider (the only provider wired in Phase 1).

Implements the LLMProvider interface against Groq's OpenAI-compatible API.
Learned from Phase 0.5 (measured): a browser-like User-Agent is required
(Cloudflare 1010 otherwise); 429s carry clean retry semantics; qwen models
enforce a 1,000 output-token/minute cap, so large single requests should be
chunked by callers.
"""
from __future__ import annotations

import json
import logging
import time
import urllib.error
import urllib.request

import http.client

from .. import limits
from .base import (AuthError, LLMProvider, LLMResponse,
                   ProviderUnavailableError, QuotaExhaustedError, RateLimitError)

logger = logging.getLogger(__name__)

_API_URL = "https://api.groq.com/openai/v1/chat/completions"
_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) BeyondApp/0.1"


class GroqProvider(LLMProvider):
    def __init__(self, model: str, api_key: str):
        self.model = model
        self._key = api_key

    @property
    def name(self) -> str:  # e.g. "groq:openai/gpt-oss-120b"
        return f"groq:{self.model}"

    def available(self) -> bool:
        return bool(self._key)

    def complete(self, messages: list[dict], *, temperature: float = 0.3,
                 max_tokens: int = 2000, json_mode: bool = False) -> LLMResponse:
        body = {"model": self.model, "messages": messages,
                "temperature": temperature, "max_tokens": max_tokens}
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        req = urllib.request.Request(
            _API_URL, data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {self._key}",
                     "User-Agent": _UA})
        t0 = time.time()
        try:
            budget = limits.get_groq_call_budget()
            if budget.reserve_slot("llm_chat", self.model) is None:
                logger.warning(
                    "Groq outgoing call BLOCKED by call budget (%d/%s) channel=llm_chat model=%s",
                    budget.spent(), budget.max_calls, self.model,
                )
                raise QuotaExhaustedError(f"Groq request limit reached ({self.model})")
            with urllib.request.urlopen(req, timeout=180) as r:
                raw = r.read()
        except urllib.error.HTTPError as e:
            if e.code == 429:
                raise RateLimitError(f"groq 429 ({self.model})")
            if e.code in (401, 403):
                # permanent credential failure — same key is shared by every
                # Groq provider, so fail fast instead of burning the chain
                raise AuthError(f"groq HTTP {e.code}: credential rejected ({self.model})")
            raise ProviderUnavailableError(f"groq HTTP {e.code} ({self.model})")
        except (urllib.error.URLError, TimeoutError, ConnectionError,
                http.client.HTTPException) as e:
            # genuine transport failures only — programming errors
            # (NameError/AttributeError/TypeError/AssertionError) are NOT
            # caught here and must surface as bugs
            raise ProviderUnavailableError(f"groq unreachable ({type(e).__name__})")
        latency = time.time() - t0
        try:
            data = json.loads(raw)
        except (json.JSONDecodeError, UnicodeDecodeError):
            # HTTP 200 with unparseable body = recoverable provider failure
            raise ProviderUnavailableError(f"groq returned malformed JSON body ({self.model})")
        try:
            content = data["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError, TypeError):
            raise ProviderUnavailableError(f"groq malformed response ({self.model})")
        usage = data.get("usage") or {}
        return LLMResponse(
            content=content, provider=self.name, model=self.model,
            prompt_tokens=usage.get("prompt_tokens", 0),
            completion_tokens=usage.get("completion_tokens", 0),
            latency_s=latency, json_mode=json_mode)


def build_chain_from_config(chain_spec: list[str], groq_api_key: str):
    """Build the LLMChain from entries like 'groq:openai/gpt-oss-120b'.

    Unknown providers raise ValueError immediately (fail fast at startup)
    so a typo can never silently reduce the chain.
    """
    from .base import LLMChain
    providers = []
    for entry in chain_spec:
        provider, _, model = entry.partition(":")
        if provider == "groq":
            providers.append(GroqProvider(model, groq_api_key))
        else:
            raise ValueError(
                f"Unknown LLM provider '{provider}' in chain entry '{entry}'. "
                "Cloudflare/OpenRouter are planned but not wired yet.")
    return LLMChain(providers)
