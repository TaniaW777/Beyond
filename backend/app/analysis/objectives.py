"""Deterministic validation and keyword fallback for profile objectives (DQ1).

Validates structured objectives extracted by the profile analyzer against the
user's actual submitted text. Hallucinated quotes are dropped. If no valid
objectives are found, a conservative English/French keyword fallback extracts
stated objectives from the profile input fields.
"""
from __future__ import annotations

import re
from typing import Optional

from ..schemas import Objective, ObjectiveType, ProfileInput

_VALID_TYPES = {t.value for t in ObjectiveType}

_VALID_COMPENSATION = {"paid", "unpaid", "any", "unknown"}
_VALID_SCHEDULE = {"full_time", "part_time", "unknown"}
_VALID_HORIZON = {"now", "later"}

_FUTURE_PATTERNS = re.compile(
    r"\b(in (?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|fifteen|twenty|a few|several)\+? years|"
    r"within (?:\d+|two|three|four|five|six|seven|eight|nine|ten|several)(?:\s+to\s+(?:\d+|five|ten|fifteen|twenty))? years|"
    r"next decade|in the future|future|eventually|long-term|long term|"
    r"later in my career|career aspiration|aspire to become|"
    r"dans le futur|à long terme|plus tard|dans \d+ ans)\b",
    re.IGNORECASE,
)

_CAREER_RESEARCH_PATTERN = re.compile(
    r"\b(?:applied\s+(?:[a-z]+\s+){0,3}researcher|research\s+scientist|researcher|principal\s+investigator)\b",
    re.IGNORECASE,
)
_CAREER_JOB_PATTERN = re.compile(
    r"\b(?:engineer|developer|analyst|scientist|architect|consultant|specialist|manager|work as)\b",
    re.IGNORECASE,
)

_IMMEDIATE_PATTERNS = re.compile(
    r"\b(now|immediate|this summer|this year|right now|currently|seeking|looking for|"
    r"urgent|apply now|upcoming cycle|maintenant|cet été|cette année|actuellement)\b",
    re.IGNORECASE,
)

# English and French keyword matchers for conservative fallback
_KEYWORD_RULES: list[tuple[str, re.Pattern]] = [
    ("part_time_job", re.compile(
        r"\b(part-time jobs?|part time jobs?|part-time work|student jobs?|"
        r"temps partiel|travail à temps partiel|jobs? étudiant)\b", re.IGNORECASE)),
    ("internship", re.compile(
        r"\b(internships?|summer internships?|research internships?|industrial placements?|"
        r"co-?ops?|placements?|stages?|stagiaires?)\b", re.IGNORECASE)),
    ("job", re.compile(
        r"\b(entry-level jobs?|full-time jobs?|junior roles?|graduate jobs?|employment|"
        r"emplois?|postes?|travail à plein temps|premier emploi)\b", re.IGNORECASE)),
    ("scholarship", re.compile(
        r"\b(scholarships?|fully funded|tuition grants?|study funding|"
        r"bourses?(?: d'études)?|financements? d'études)\b", re.IGNORECASE)),
    ("fellowship", re.compile(
        r"\b(fellowships?|bourses? de recherche)\b", re.IGNORECASE)),
    ("research_position", re.compile(
        r"\b(research assistantships?|research assistants?|lab assistants?|research positions?|"
        r"research lab positions?|lab positions?|postes? de recherche|assistants? de recherche)\b", re.IGNORECASE)),
    ("degree_program", re.compile(
        r"\b(master'?s degrees?|phd programs?|doctoral programs?|doctorates?|msc programs?|"
        r"masters?|doctorats?|programmes? de master)\b", re.IGNORECASE)),
]


def _normalize_ws(s: str) -> str:
    """Collapses whitespace and strips punctuation for robust matching."""
    return " ".join(s.lower().split())


def _find_quote_in_fields(quote: str, field_texts: dict[str, str]) -> tuple[bool, list[str]]:
    """Checks if quote appears in any of the profile fields."""
    norm_quote = _normalize_ws(quote)
    if not norm_quote or len(norm_quote) < 3:
        return False, []
    
    found_in = []
    for field_name, text in field_texts.items():
        norm_text = _normalize_ws(text)
        if norm_quote in norm_text:
            found_in.append(field_name)
    return bool(found_in), found_in


def _determine_horizon(quote: str, source_fields: list[str], full_text: str) -> str:
    """Distinguishes immediate opportunity requests from future aspirations."""
    if _FUTURE_PATTERNS.search(quote):
        return "later"
    if "immediate_priority" in source_fields:
        return "now"
    if _IMMEDIATE_PATTERNS.search(quote):
        return "now"
    # If quote only appears in career_goals and career_goals contains future markers
    if source_fields == ["career_goals"] and _FUTURE_PATTERNS.search(full_text):
        return "later"
    return "now"


def _determine_compensation(text: str) -> str:
    if re.search(r"\b(unpaid|volunteer|bénévole|non rémunéré)\b", text, re.IGNORECASE):
        return "unpaid"
    if re.search(r"\b(paid|stipend|funded|rémunéré|payé)\b", text, re.IGNORECASE):
        return "paid"
    return "unknown"


def _determine_schedule(text: str) -> str:
    if re.search(r"\b(part-time|part time|temps partiel)\b", text, re.IGNORECASE):
        return "part_time"
    if re.search(r"\b(full-time|full time|temps plein|plein temps)\b", text, re.IGNORECASE):
        return "full_time"
    return "unknown"


def _extract_primary_field(profile: Any) -> Optional[str]:
    if isinstance(profile, dict):
        targets = profile.get("target_fields_specializations") or []
        if targets and isinstance(targets, list):
            return targets[0]
        return profile.get("primary_field") or profile.get("field_of_study")
    targets = getattr(profile, "target_fields_specializations", None)
    if targets and isinstance(targets, list):
        return targets[0]
    return getattr(profile, "primary_field", None) or getattr(profile, "field_of_study", None)


def _extract_field_text(obj: Any, *attr_names: str) -> str:
    for name in attr_names:
        val = None
        if isinstance(obj, dict):
            val = obj.get(name)
        else:
            val = getattr(obj, name, None)
        if val is not None:
            if isinstance(val, list):
                return " ".join(str(x) for x in val if x).strip()
            return str(val).strip()
    return ""


def validate_objectives(raw_objectives: list[Objective], profile: Any) -> list[Objective]:
    """Validates and deduplicates objectives, falling back to keywords if empty.

    1. Rejects hallucinated objectives whose quote does not appear in user input.
    2. Enforces valid enums and assigns source fields.
    3. Normalizes horizons (now vs later).
    4. Deduplicates identical objectives.
    5. Fallback: conservative regex keyword extraction if no valid objectives exist.
    """
    field_texts = {
        "immediate_priority": _extract_field_text(profile, "immediate_priority"),
        "career_goals": _extract_field_text(profile, "career_goals"),
        "personal_story": _extract_field_text(profile, "personal_story_background", "personal_story"),
        "primary_field": _extract_field_text(profile, "target_fields_specializations", "primary_field", "field_of_study"),
    }
    primary_field = _extract_primary_field(profile) or field_texts["primary_field"] or None
    full_text = " ".join(filter(None, field_texts.values()))
    norm_full_text = _normalize_ws(full_text)

    validated: list[Objective] = []
    seen_keys: set[tuple[str, str, str, str, str]] = set()

    for obj in raw_objectives:
        quote = (obj.quote or "").strip()
        matched, sources = _find_quote_in_fields(quote, field_texts)
        if not matched:
            # Hallucinated quote or quote not in user's profile text — drop
            continue

        obj_type = obj.type if obj.type in _VALID_TYPES else "other"
        comp = obj.compensation if obj.compensation in _VALID_COMPENSATION else _determine_compensation(quote)
        sched = obj.schedule if obj.schedule in _VALID_SCHEDULE else _determine_schedule(quote)
        
        horizon = obj.horizon if obj.horizon in _VALID_HORIZON else _determine_horizon(quote, sources, full_text)
        # Check if text context explicitly indicates future aspiration
        if _FUTURE_PATTERNS.search(quote):
            horizon = "later"

        field_val = obj.field or primary_field or None

        key = (
            obj_type,
            (obj.level or "").lower().strip(),
            comp,
            sched,
            (field_val or "").lower().strip()
        )
        if key in seen_keys:
            # Consolidate duplicate: update sources on existing
            for existing in validated:
                existing_key = (
                    existing.type,
                    (existing.level or "").lower().strip(),
                    existing.compensation,
                    existing.schedule,
                    (existing.field or "").lower().strip()
                )
                if existing_key == key:
                    for src in sources:
                        if src not in existing.source_fields:
                            existing.source_fields.append(src)
            continue

        seen_keys.add(key)
        validated.append(Objective(
            id=f"o{len(validated) + 1}",
            type=obj_type,
            field=field_val,
            level=obj.level,
            compensation=comp,
            schedule=sched,
            geography=obj.geography,
            horizon=horizon,
            quote=quote,
            source_fields=sources or obj.source_fields or ["immediate_priority"],
        ))

    if validated:
        _supplement_future_career_goal(validated, field_texts, primary_field)
        return validated

    # Deterministic Keyword Fallback (English and French)
    fallback_objectives = _keyword_fallback(field_texts, primary_field)
    _supplement_future_career_goal(fallback_objectives, field_texts, primary_field)
    return fallback_objectives


def _infer_career_goal_type(career_text: str) -> str:
    for obj_type, pattern in _KEYWORD_RULES:
        if pattern.search(career_text):
            return obj_type
    if _CAREER_RESEARCH_PATTERN.search(career_text):
        return "research_position"
    if _CAREER_JOB_PATTERN.search(career_text):
        return "job"
    return "other"


def _supplement_future_career_goal(
    objectives: list[Objective],
    field_texts: dict[str, str],
    primary_field: Optional[str],
) -> None:
    """Ensure explicit long-term career goals are preserved as horizon='later'
    when omitted by model extraction or keyword rules."""
    career_text = (field_texts.get("career_goals") or "").strip()
    if not career_text:
        return
    if any("career_goals" in (getattr(o, "source_fields", None) or []) for o in objectives):
        return
    if not _FUTURE_PATTERNS.search(career_text):
        return

    obj_type = _infer_career_goal_type(career_text)
    quote = career_text[:300].strip()
    # Avoid duplicating an existing objective with the exact same (type, horizon='later')
    if any(o.type == obj_type and o.horizon == "later" for o in objectives):
        return
    objectives.append(Objective(
        id=f"o{len(objectives) + 1}",
        type=obj_type,
        field=primary_field or None,
        level=None,
        compensation=_determine_compensation(career_text),
        schedule=_determine_schedule(career_text),
        geography=None,
        horizon="later",
        quote=quote,
        source_fields=["career_goals"],
    ))


def _keyword_fallback(field_texts: dict[str, str], primary_field: Optional[str]) -> list[Objective]:
    """Conservative keyword extraction over the 4 profile fields in priority order."""
    objectives: list[Objective] = []
    seen_types: set[str] = set()

    # Search immediate_priority first, then career_goals, then story, then primary_field
    field_order = ["immediate_priority", "career_goals", "personal_story", "primary_field"]
    full_text = " ".join(filter(None, field_texts.values()))

    for field_name in field_order:
        text = field_texts.get(field_name, "")
        if not text:
            continue

        for obj_type, pattern in _KEYWORD_RULES:
            match = pattern.search(text)
            if not match:
                continue

            if obj_type in seen_types:
                continue

            quote = match.group(0)
            seen_types.add(obj_type)

            # Determine horizon
            is_future = bool(_FUTURE_PATTERNS.search(quote) or (
                field_name == "career_goals" and _FUTURE_PATTERNS.search(text)
            ))
            horizon = "later" if is_future else "now"

            comp = _determine_compensation(text)
            sched = _determine_schedule(text)

            objectives.append(Objective(
                id=f"o{len(objectives) + 1}",
                type=obj_type,
                field=primary_field or None,
                level=None,
                compensation=comp,
                schedule=sched,
                geography=None,
                horizon=horizon,
                quote=quote,
                source_fields=[field_name],
            ))

    return objectives
