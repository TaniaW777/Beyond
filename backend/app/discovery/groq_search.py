"""Groq built-in browser search as the live discovery provider.

Phase 0.5 measured: each call costs 11K–125K tokens against a rolling 200K/day
per-model budget; 'keep browsing brief' + low reasoning effort keeps it at the
low end. This provider tracks estimated spend and refuses (SearchQuotaExhaustedError)
once the configured budget is consumed — never silently over-spending into 429s.
"""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request

from ..schemas import OpportunityCandidate
from .base import (DiscoveryProvider, DiscoveryResult, SearchQuotaExhaustedError)

_API_URL = "https://api.groq.com/openai/v1/chat/completions"
_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) BeyondApp/0.1"

_PROMPT = ("You are an opportunity-discovery assistant. Using web search, find REAL "
           "opportunities matching: {q}. For EACH opportunity report only: exact program/"
           "opportunity name, host organization, and the official (or most authoritative) "
           "source URL. Add 1-2 sentences of raw context about what the page indicates. "
           "If you saw funding, deadline or eligibility text, you may include it ONLY as "
           "raw unverified context — do not present it as fact. Only include what you "
           "actually found on the web; do not invent opportunities or URLs. Prefer "
           "including lesser-known and university-department programs alongside famous "
           "ones. Keep browsing brief.")


class GroqSearchProvider(DiscoveryProvider):
    name = "groq_browser_search"

    def __init__(self, api_key: str, model: str = "openai/gpt-oss-120b",
                 token_budget: int = 200_000):
        self._key = api_key
        self.model = model
        self.token_budget = token_budget
        self.tokens_spent = 0  # rolling estimate; reset by ops or process restart

    def available(self) -> bool:
        return bool(self._key)

    def _extract_candidates(self, text: str) -> list[OpportunityCandidate]:
        """Extract (name, url) pairs from the answer. Deliberately conservative:
        only URLs explicitly present in the response become candidates."""
        candidates, seen = [], set()
        blocks = re.split(r"\n(?=\d+\.|\*\*\d+|\|)", text)
        for block in blocks:
            urls = re.findall(r"https?://[^\s|)\]\"<>]+", block.replace("\u2011", "-"))
            url = urls[0].rstrip(".,;") if urls else None
            title = re.sub(r"[*#|]", "", block.strip().splitlines()[0]).strip(" -–")[:120]
            if not title or len(title) < 4:
                continue
            key = url or title
            if key in seen:
                continue
            seen.add(key)
            candidates.append(OpportunityCandidate(
                name=title, url=url, source="live_search",
                discovered_via=self.name, raw_details=block[:600]))
        return candidates

    def discover(self, query: str, *, max_results: int = 8) -> DiscoveryResult:
        if self.tokens_spent >= self.token_budget:
            raise SearchQuotaExhaustedError(
                f"estimated {self.tokens_spent}/{self.token_budget} tokens already spent today")
        body = json.dumps({
            "model": self.model,
            "messages": [{"role": "user", "content": _PROMPT.format(q=query)}],
            "tools": [{"type": "browser_search"}],
            "max_completion_tokens": 3000,
            "reasoning_effort": "low",
        }).encode()
        req = urllib.request.Request(
            _API_URL, data=body,
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {self._key}",
                     "User-Agent": _UA})
        t0 = time.time()
        try:
            with urllib.request.urlopen(req, timeout=240) as r:
                data = json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429:
                raise SearchQuotaExhaustedError(f"groq search 429 ({self.model})")
            raise SearchQuotaExhaustedError(f"groq search HTTP {e.code}")
        text = (data.get("choices") or [{}])[0].get("message", {}).get("content", "") or ""
        spent = (data.get("usage") or {}).get("total_tokens", 0)
        self.tokens_spent += spent
        return DiscoveryResult(
            candidates=self._extract_candidates(text)[:max_results],
            live_search_used=True, degraded=False,
            provider=self.name, tokens_spent=spent)
