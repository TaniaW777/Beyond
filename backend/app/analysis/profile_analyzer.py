"""Phase 2A — Brain: profile analysis.

Turns free-text user input into a structured ProfileAnalysis whose contract is
the amendment's requirement: preserve user evidence, goals, constraints, gaps,
uncertainties, and search-relevant signals for the later Eyes -> Verification ->
Matching pipeline. This module does NOT search, verify, or match.

Honesty rules enforced here:
- Only information the user actually provided or that is directly inferable may
  appear as explicitly_stated=True; anything inferred is flagged.
- Unknown signal fields stay null — the analyzer never guesses.
- If the LLM returns unparseable output after a repair attempt, we fail loudly
  (AnalysisError) rather than degrade to a fabricated profile.
"""
from __future__ import annotations

import json
import re

from pydantic import ValidationError

from ..llm.base import LLMChain, QuotaExhaustedError
from ..schemas import ProfileAnalysis, utcnow

_SYSTEM = (
    "You are Beyond's profile analyst. You extract a structured profile from "
    "free-text user input. You NEVER invent facts. Only include evidence, goals "
    "and constraints the user actually stated; mark anything you inferred (not "
    "literally stated) with explicitly_stated=false. Signal fields you cannot "
    "establish must be null. Record genuine unknowns as uncertainties, and "
    "missing/weak areas as gaps with why_it_matters for scholarship eligibility "
    "or competitiveness. Respond with STRICT JSON only, matching this schema:\n"
    "{\n"
    '  "narrative_summary": "2-3 sentence strategic summary",\n'
    '  "user_evidence": [{"kind": "graduation_date|experience|award|skill|'
    "publication|language|other\", "
    '"value": "...", "note": "optional"}],\n'
    '  "goals": ["..."],\n'
    '  "constraints": [{"kind": "graduation_timing|funding_requirement|'
    "geographic_preference|degree_preference|other\", "
    '"value": "...", "explicitly_stated": true}],\n'
    '  "profile_gaps": [{"area": "...", "why_it_matters": "...", "severity": '
    '"low|medium|high"}],\n'
    '  "profile_uncertainties": [{"point": "...", "how_to_resolve": "..."}],\n'
    '  "search_signals": {"current_field": null, "target_field": null, '
    '"expected_graduation": null, "target_degree": null, "funding_requirement": '
    'null, "geography": null, "level_of_study_detail": null, "additional": {}}\n'
    "}\n"
    "Example: 'Computer Science student graduating July/August 2027, interested "
    "in ML/AI Master\\'s, requires full funding.' must yield search_signals "
    "current_field='Computer Science', target_field='ML/AI', "
    "expected_graduation='July/August 2027', target_degree=\"Master's\", "
    "funding_requirement='Fully funded' — and an uncertainty that the exact "
    "graduation date may require confirmation."
)

_USER_TMPL = "User profile input:\n\"\"\"\n{profile_text}\n\"\"\"\n\nProduce the strict JSON profile analysis."

_REPAIR_TMPL = (
    "Your previous output was invalid ({error}). Return ONLY corrected, valid "
    "JSON matching the schema exactly. Previous output:\n{previous}")


class AnalysisError(Exception):
    """Profile analysis could not be produced honestly."""


def _strip_fences(text: str) -> str:
    return re.sub(r"^```(json)?\s*|\s*```$", "", text.strip(), flags=re.M)


class ProfileAnalyzer:
    def __init__(self, chain: LLMChain, max_repair_attempts: int = 1):
        self.chain = chain
        self.max_repair_attempts = max_repair_attempts

    def analyze(self, profile_text: str) -> ProfileAnalysis:
        if not profile_text.strip():
            raise AnalysisError("empty profile text")
        messages: list[dict] = [
            {"role": "system", "content": _SYSTEM},
            {"role": "user", "content": _USER_TMPL.format(profile_text=profile_text)}]
        last_error = ""
        excluded: set[str] = set()   # providers that returned unparseable output
        for attempt in range(1 + self.max_repair_attempts):
            try:
                resp = self.chain.complete(messages, temperature=0.2,
                                           max_tokens=2500, json_mode=True,
                                           exclude=excluded or None)
            except QuotaExhaustedError as e:
                raise AnalysisError(f"LLM capacity exhausted: {e}") from e
            try:
                return self._parse(resp.content, resp.provider)
            except _ParseFailure as e:
                last_error = str(e)
                excluded.add(resp.provider)   # next attempt tries a different provider
                messages.append({"role": "assistant", "content": resp.content})
                messages.append({"role": "user", "content":
                                 _REPAIR_TMPL.format(error=last_error,
                                                     previous=resp.content[:2000])})
        raise AnalysisError(f"profile analysis failed after repair attempt: {last_error}")

    def _parse(self, content: str, provider: str) -> ProfileAnalysis:
        try:
            data = json.loads(_strip_fences(content))
            analysis = ProfileAnalysis.model_validate(data)
        except (json.JSONDecodeError, ValidationError, ValueError) as e:
            raise _ParseFailure(f"{type(e).__name__}: {str(e)[:300]}") from e
        analysis.provider = provider
        analysis.analyzed_at = utcnow()
        return analysis


class _ParseFailure(Exception):
    pass
