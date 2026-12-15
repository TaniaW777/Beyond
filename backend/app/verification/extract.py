"""Phase 2C — evidence extraction.

LLM-assisted extraction STRICTLY grounded in the fetched page text. The model
receives the page text and returns verbatim snippets with values; it is
forbidden from using background knowledge. Deterministic fallbacks exist:
empty extraction is valid (NOT_FOUND), malformed output fails safely.
"""
from __future__ import annotations

import json
import re

from pydantic import BaseModel, ValidationError

from dataclasses import dataclass, field

from ..limits import LLMBusyError
from ..llm.base import LLMChain, QuotaExhaustedError
from ..schemas import ClaimCategory, utcnow

_MAX_PAGE_CHARS_FOR_PROMPT = 12_000

_SYSTEM = (
    "You extract factual evidence from a web page for opportunity verification. "
    "You will receive page text. Extract ONLY information explicitly present in "
    "that text. NEVER use background knowledge about the organization or program. "
    "If the text does not mention something, do not report it.\n"
    "Return STRICT JSON (no markdown): {\"evidence\": [ {\"category\": \"<one of the "
    "categories below>\", \"value\": \"<concise extracted value>\", \"snippet\": "
    "\"<VERBATIM quote from the page text supporting the value>\", \"explicit\": "
    "<true|false>, \"qualifiers\": [\"up to\", \"competitive\", ...], "
    "\"evidence_date\": \"<date the page itself states, or null>\"} ]}\n"
    "Categories: " + ", ".join(c.value for c in ClaimCategory) + "\n"
    "Rules:\n"
    "1. snippet MUST be copied character-for-character from the page text.\n"
    "2. explicit=false only when the text implies but does not state the value.\n"
    "3. Preserve qualifiers (up to / selected students / subject to availability / "
    "competitive / may / can apply separately / for eligible applicants) — they "
    "materially affect claims.\n"
    "4. For deadlines: only extract what is stated. 'Applications usually open in "
    "January' is recurring language — value must keep that wording, NOT a date.\n"
    "5. For funding: never convert 'scholarship available' into 'fully funded'; "
    "keep coverage wording verbatim in the value.\n"
    "6. Empty list is a valid answer."
)

_CATEGORIES = {c.value for c in ClaimCategory}


class EvidenceDraft(BaseModel):
    category: ClaimCategory
    value: str
    snippet: str
    explicit: bool = True
    qualifiers: list[str] = []
    evidence_date: str | None = None
    source_url: str = ""
    source_official: bool = False
    extracted_at: str = ""


class ExtractionError(Exception):
    pass


def _strip_fences(text: str) -> str:
    return re.sub(r"^```(json)?\s*|\s*```$", "", text.strip(), flags=re.M)


@dataclass
class ExtractionOutcome:
    """B6 (spec 7.4): the result of one extraction, and whether its failure is
    temporary (provider quota or a busy llm slot), so it mustn't be stored as a
    final verification outcome."""
    drafts: list = field(default_factory=list)
    warning: str | None = None
    transient: bool = False


class EvidenceExtractor:
    """Uses the existing LLM chain; malformed output -> one repair attempt ->
    safe failure (empty result with note, never fabricated evidence)."""

    def __init__(self, chain: LLMChain, max_repair_attempts: int = 1):
        self.chain = chain
        self.max_repair_attempts = max_repair_attempts

    def extract(self, page_text: str, source_url: str,
                source_official: bool) -> tuple[list[EvidenceDraft], str | None]:
        """Returns (drafts, warning). Empty drafts with a warning is a valid,
        honest outcome. LLMBusyError propagates (S2)."""
        outcome = self._extract(page_text, source_url, source_official, busy_is_transient=False)
        return outcome.drafts, outcome.warning

    def extract_detailed(self, page_text: str, source_url: str,
                         source_official: bool) -> "ExtractionOutcome":
        """B6 (spec 7.4): like extract(), but says whether a failure is
        temporary. Provider quota (QuotaExhaustedError) and a busy llm slot
        (LLMBusyError) are transient: the caller must not store the result as
        a final outcome. Subclasses that override only extract() are honoured
        (their outcome is never transient)."""
        if type(self).extract is not EvidenceExtractor.extract:
            drafts, warning = self.extract(page_text, source_url, source_official)
            return ExtractionOutcome(drafts, warning, transient=False)
        return self._extract(page_text, source_url, source_official, busy_is_transient=True)

    def _extract(self, page_text: str, source_url: str, source_official: bool, *,
                 busy_is_transient: bool) -> "ExtractionOutcome":
        if not page_text or not page_text.strip():
            return ExtractionOutcome([], "no extractable page text")
        messages = [
            {"role": "system", "content": _SYSTEM},
            {"role": "user", "content": "PAGE TEXT:\n" + page_text[:_MAX_PAGE_CHARS_FOR_PROMPT]}]
        excluded: set[str] = set()
        last_error = ""
        for _ in range(1 + self.max_repair_attempts):
            try:
                resp = self.chain.complete(messages, temperature=0.0,
                                           max_tokens=3000, json_mode=True,
                                           exclude=excluded or None)
            except QuotaExhaustedError as e:
                err_msg = str(e).lower()
                if excluded and not ("ceiling reached" in err_msg or "request limit reached" in err_msg):
                    # every remaining provider was excluded after malformed
                    # output: a bad-output failure, not temporary capacity
                    return ExtractionOutcome(
                        [], f"extraction failed after repair: {last_error}")
                return ExtractionOutcome([], f"LLM capacity exhausted: {e}", transient=True)
            except LLMBusyError:
                if not busy_is_transient:
                    raise                          # S2: extract() lets it propagate
                return ExtractionOutcome([], "LLM busy: no model slot was free in time",
                                         transient=True)
            try:
                drafts = self._parse(resp.content, source_url, source_official)
                return ExtractionOutcome(drafts, None)
            except _ParseFailure as e:
                last_error = str(e)
                excluded.add(resp.provider)
                messages.append({"role": "assistant", "content": resp.content})
                messages.append({"role": "user", "content":
                                 f"Previous output invalid ({last_error}). Return ONLY "
                                 "corrected valid JSON."})
        return ExtractionOutcome([], f"extraction failed after repair: {last_error}")

    def _parse(self, content: str, source_url: str,
               source_official: bool) -> list[EvidenceDraft]:
        try:
            data = json.loads(_strip_fences(content))
            raw = data.get("evidence", [])
            if not isinstance(raw, list):
                raise ValueError("evidence must be a list")
        except (json.JSONDecodeError, ValueError) as e:
            raise _ParseFailure(f"{type(e).__name__}: {str(e)[:200]}") from e
        drafts = []
        now = utcnow().isoformat()
        for item in raw:
            try:
                if item.get("category") not in _CATEGORIES:
                    continue                      # drop unknown categories, keep rest
                d = EvidenceDraft(
                    category=ClaimCategory(item["category"]),
                    value=str(item.get("value", ""))[:300],
                    snippet=str(item.get("snippet", ""))[:500],
                    explicit=bool(item.get("explicit", True)),
                    qualifiers=[str(q)[:60] for q in (item.get("qualifiers") or [])][:6],
                    evidence_date=item.get("evidence_date"),
                    source_url=source_url, source_official=source_official,
                    extracted_at=now)
                if d.value and d.snippet:
                    drafts.append(d)
            except (ValidationError, KeyError):
                continue                           # skip malformed entry, keep valid ones
        return drafts


class _ParseFailure(Exception):
    pass


class StaticEvidenceExtractor(EvidenceExtractor):
    """Deterministic extractor for tests: matches snippets present in given page
    text — no LLM at all."""
    def __init__(self, drafts: list[EvidenceDraft]):
        self.drafts = drafts

    def extract(self, page_text, source_url, source_official):
        return [d for d in self.drafts if d.snippet in (page_text or "")], None
