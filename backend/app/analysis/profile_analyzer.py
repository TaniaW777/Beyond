"""Phase 2A — Brain: profile analysis (structured input → sections A–J).

Contract: see schemas.ProfileInput / ProfileAnalysis. The analyzer's job is to
be accurate → evidence-based → useful → honest about uncertainty. It must never
fabricate degrees, grades, projects, leadership, awards, publications, work,
skills, scholarships, or achievements. Missing information is reported as
"not provided" / "insufficient evidence", never guessed.

Output discipline:
- every strength/capability carries basis ∈ fact | inference | unknown and
  evidence_refs pointing at ProfileInput field names;
- inferred skills are labeled inference, never presented as facts;
- every gap explains why it matters; every preparation priority links to a gap.

Not implemented here (Phase 2B+): search, verification, requirement extraction,
matching.
"""
from __future__ import annotations

import json
import re

from pydantic import ValidationError

from ..llm.base import LLMChain, QuotaExhaustedError
from ..schemas import ProfileAnalysis, ProfileInput, utcnow

_SCHEMA_DESCRIPTION = """{
  "profile_snapshot": "concise academic/professional snapshot (2-4 sentences)",
  "strengths": [{"statement": "...", "basis": "fact|inference", "evidence_refs": ["field_name"]}],
  "technical_capabilities": [{"skill": "...", "relevance_to_goals": "...",
                              "basis": "fact|inference", "evidence_refs": [...]}],
  "academic_profile": {"assessment": "...", "missing_information": ["..."],
                       "basis": "fact|inference|unknown"},
  "leadership_impact": {"assessment": "...", "missing_information": [...], "basis": "..."},
  "professional_readiness": {"assessment": "...", "missing_information": [...], "basis": "..."},
  "career_direction": {"current_direction": "...", "target_direction": "...",
                       "coherence": "...", "basis": "fact|inference|unknown"},
  "competitive_strengths": [{"statement": "...", "basis": "...", "evidence_refs": [...]}],
  "gaps": [{"area": "...", "why_it_matters": "...", "severity": "low|medium|high",
            "missing_evidence": "..."}],
  "preparation_priorities": [{"priority": "high|medium|low", "action": "...",
                              "addresses_gap": "gap area this action addresses"}],
  "user_evidence": [{"kind": "graduation_date|experience|award|skill|publication|language|other",
                     "value": "...", "note": "optional"}],
  "goals": ["..."],
  "constraints": [{"kind": "graduation_timing|funding_requirement|geographic_preference|degree_preference|other",
                   "value": "...", "explicitly_stated": true}],
  "profile_gaps": [{"area": "...", "why_it_matters": "...", "severity": "low|medium|high"}],
  "profile_uncertainties": [{"point": "...", "how_to_resolve": "..."}],
  "search_signals": {"current_field": null, "target_field": null,
                     "expected_graduation": null, "target_degree": null,
                     "funding_requirement": null, "geography": null,
                     "level_of_study_detail": null, "additional": {},
                     "objectives": [{"type": "internship|job|part_time_job|scholarship|fellowship|degree_program|research_position|training|competition|grant|other",
                                     "field": null, "level": null,
                                     "compensation": "paid|unpaid|any|unknown",
                                     "schedule": "full_time|part_time|unknown",
                                     "geography": null, "horizon": "now|later",
                                     "quote": "verbatim quote from user input"}]},
  "narrative_summary": "2-3 sentences"
}"""

_SYSTEM = (
    "You are Beyond's strategic profile analyst. You analyze a student/early-career "
    "profile and return STRICT JSON only (no markdown, no prose outside JSON) "
    "matching this schema:\n" + _SCHEMA_DESCRIPTION + "\n\n"
    "RULES (absolute):\n"
    "1. NEVER fabricate degrees, grades, projects, leadership roles, awards, "
    "publications, work experience, technical skills, scholarships, or achievements.\n"
    "2. Missing information must be reported as not provided / insufficient evidence "
    "in the relevant missing_information list or gaps — never guessed.\n"
    "3. basis='fact' ONLY for information explicitly supplied in the profile input "
    "(field names in evidence_refs must match the input field names exactly). "
    "A reasonable interpretation of supplied info is basis='inference'. Anything you "
    "cannot establish is 'unknown'. Never present an inference as a fact.\n"
    "4. Do not call the user 'highly competitive' without pointing to concrete "
    "evidence; strengths must state the demonstrating evidence.\n"
    "5. Every gap must explain WHY it matters for eligibility/competitiveness. "
    "Every preparation priority must address an identified gap. Use priority tiers "
    "high, medium, low.\n"
    "6. search_signals: populate only what the profile establishes; null otherwise.\n"
    "7. Section assessments use only available evidence and list what's missing.\n"
    "8. immediate_priority is the user's current objective. Order "
    "preparation_priorities by relevance to it. Set search_signals.target_degree "
    "or the opportunity type only when it states them explicitly.\n"
    "9. search_signals.objectives: extract distinct opportunities the user is actively "
    "seeking across all 4 fields (internship, job, part_time_job, scholarship, fellowship, "
    "degree_program, research_position, training, competition, grant, other). Also extract "
    "distinct long-term goals from career_goals with horizon='later' — distinguish "
    "immediate opportunities (horizon='now') from future aspirations (horizon='later'). "
    "Every objective MUST include an exact verbatim quote from the profile input in 'quote'. "
    "Never combine different opportunity types into one."
)

_USER_TMPL = "Profile input (field: value lines):\n{profile_fields}\n\nProduce the strict JSON analysis."

_REPAIR_TMPL = (
    "Your previous output was invalid ({error}). Return ONLY corrected, valid JSON "
    "matching the schema exactly. Previous output:\n{previous}")


class AnalysisError(Exception):
    """Profile analysis could not be produced honestly."""


def _strip_fences(text: str) -> str:
    return re.sub(r"^```(json)?\s*|\s*```$", "", text.strip(), flags=re.M)


class ProfileAnalyzer:
    def __init__(self, chain: LLMChain, max_repair_attempts: int = 1):
        self.chain = chain
        self.max_repair_attempts = max_repair_attempts

    def analyze(self, profile: ProfileInput | str) -> ProfileAnalysis:
        """Accepts the structured ProfileInput (preferred) or raw text."""
        if isinstance(profile, ProfileInput):
            fields = profile.to_prompt_text()
            if fields == "(empty profile)":
                raise AnalysisError("profile is empty — nothing to analyze")
        else:
            fields = profile.strip()
            if not fields:
                raise AnalysisError("profile is empty — nothing to analyze")
        messages: list[dict] = [
            {"role": "system", "content": _SYSTEM},
            {"role": "user", "content": _USER_TMPL.format(profile_fields=fields)}]
        last_error = ""
        excluded: set[str] = set()   # providers that returned unparseable output
        for _ in range(1 + self.max_repair_attempts):
            try:
                resp = self.chain.complete(messages, temperature=0.2,
                                           max_tokens=4000, json_mode=True,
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
                                                     previous=resp.content[:2500])})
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
