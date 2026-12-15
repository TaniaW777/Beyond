"""Beyond configuration — environment-variable management and validation.

Secrets are read from the environment (or a local .env file, gitignored).
They are held in memory only and must never be logged or serialized.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

try:  # optional: load .env if python-dotenv is installed
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


class ConfigError(Exception):
    """Raised when required configuration is missing or malformed."""


@dataclass
class Settings:
    groq_api_key: str = ""
    llm_chain: list[str] = field(default_factory=lambda: [
        "groq:openai/gpt-oss-120b",
        "groq:openai/gpt-oss-20b",
        "groq:qwen/qwen3.8-27b",
    ])
    discovery_token_budget: int = 200_000
    session_ttl_seconds: int = 3_600
    cors_origins: list[str] = field(default_factory=list)
    groq_call_budget: int | None = None
    # Phase 2B S2 (§11.2.4): 0 = use the TCP peer address. N > 0 = use the N-th
    # X-Forwarded-For entry from the right. Only set it behind N real trusted
    # proxies: otherwise any client can fake its address and escape per-IP limits.
    trusted_proxy_hops: int = 0

    @property
    def search_budget_threshold(self) -> int:
        """Discovery pre-check threshold (§11.2.3): min(12,000, budget)."""
        return min(12_000, self.discovery_token_budget)

    def validate(self) -> None:
        errors: list[str] = []
        if not self.groq_api_key:
            errors.append("GROQ_API_KEY is not set (required: the only wired LLM provider is Groq)")
        if not self.llm_chain:
            errors.append("LLM_CHAIN is empty")
        for entry in self.llm_chain:
            if len(entry.split(":", 1)) != 2 or not entry.split(":", 1)[1]:
                errors.append(f"LLM_CHAIN entry '{entry}' must look like provider:model")
        if self.discovery_token_budget <= 0:
            errors.append("DISCOVERY_TOKEN_BUDGET must be positive")
        if self.session_ttl_seconds <= 0:
            errors.append("SESSION_TTL_SECONDS must be positive")
        hops = self.trusted_proxy_hops
        if isinstance(hops, bool) or not isinstance(hops, int) or hops < 0:
            errors.append("TRUSTED_PROXY_HOPS must be a whole number >= 0")
        call_budget = self.groq_call_budget
        if call_budget is not None and (
            isinstance(call_budget, bool) or not isinstance(call_budget, int) or call_budget < 0
        ):
            errors.append("GROQ_CALL_BUDGET must be a whole number >= 0")
        if errors:
            raise ConfigError("; ".join(errors))


def load_settings() -> Settings:
    chain_raw = os.environ.get("LLM_CHAIN", "")
    chain = [e.strip() for e in chain_raw.split(",") if e.strip()] or Settings().llm_chain
    origins_raw = os.environ.get("CORS_ORIGINS", "")
    return Settings(
        groq_api_key=os.environ.get("GROQ_API_KEY", "").strip(),
        llm_chain=chain,
        discovery_token_budget=int(os.environ.get("DISCOVERY_TOKEN_BUDGET", 200_000)),
        session_ttl_seconds=int(os.environ.get("SESSION_TTL_SECONDS", 3_600)),
        cors_origins=[o.strip() for o in origins_raw.split(",") if o.strip()],
        trusted_proxy_hops=_parse_hops(os.environ.get("TRUSTED_PROXY_HOPS", "0")),
        groq_call_budget=_parse_optional_nonneg_int(os.environ.get("GROQ_CALL_BUDGET", "")),
    )


def _parse_optional_nonneg_int(raw: str):
    """None when unset/blank, whole int when valid, or raw string for validate()."""
    raw = (raw or "").strip()
    if raw == "":
        return None
    try:
        return int(raw, 10)
    except ValueError:
        return raw


def _parse_hops(raw: str):
    """A whole number, or the raw text so Settings.validate() can report it."""
    raw = (raw or "").strip()
    if raw == "":
        return 0
    try:
        return int(raw, 10)
    except ValueError:
        return raw
