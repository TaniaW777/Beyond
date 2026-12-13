"""Phase 2D — deterministic normalization for matching.

Controlled field-relatedness groups and region mappings. No keyword-free
guessing: a relation exists only if both fields map into the same group
(or are literally equal after normalization). CS is NOT related to medicine
just because an opportunity mentions AI.
"""
from __future__ import annotations

import re

from ..schemas import ObjectiveType

_WORD = re.compile(r"[a-z0-9]+")

# controlled relatedness groups (deterministic; extended conservatively)
_FIELD_GROUPS = [
    {"computer science", "computing", "informatics", "software engineering",
     "cs"},
    {"artificial intelligence", "ai", "machine learning", "ml", "deep learning",
     "data science", "ds", "nlp", "computer vision", "ai/ml", "ml/ai"},
    {"statistics", "mathematics", "maths", "applied mathematics",
     "quantitative methods"},
    {"electrical engineering", "electronics", "computer engineering",
     "embedded systems"},
    {"physics", "quantum computing"},
    {"biology", "bioinformatics", "computational biology", "genomics"},
    {"climate science", "environmental science", "geospatial", "gis",
     "earth observation"},
    {"medicine", "nursing", "public health", "epidemiology"},
    {"law", "legal studies"},
    {"journalism", "media", "communications"},
    {"economics", "finance", "development studies", "public policy",
     "international relations"},
]

_AFRICA = {
    "kenya", "uganda", "tanzania", "nigeria", "ghana", "rwanda", "ethiopia",
    "south africa", "egypt", "morocco", "zimbabwe", "zambia", "malawi",
    "cameroon", "senegal", "mozambique", "botswana", "namibia", "sudan",
    "somalia", "tunisia", "algeria", "libya", "angola", "congo", "drc",
    "ivory coast", "cote d'ivoire", "mali", "niger", "chad", "burkina faso",
    "benin", "togo", "gabon", "madagascar", "mauritius", "seychelles",
}
_REGIONS = {"africa": _AFRICA | {"africa"},
            "europe": {"europe", "germany", "france", "netherlands", "belgium",
                       "uk", "united kingdom", "ireland", "spain", "italy",
                       "sweden", "norway", "finland", "denmark", "poland",
                       "switzerland", "austria", "portugal", "greece"},
            "asia": {"asia", "india", "china", "japan", "pakistan", "bangladesh",
                     "indonesia", "vietnam", "philippines", "thailand",
                     "sri lanka", "nepal"},
            "latin america": {"latin america", "brazil", "mexico", "argentina",
                              "chile", "colombia", "peru", "bolivia",
                              "ecuador", "venezuela"},
            "north america": {"usa", "united states", "canada", "america",
                              "north america"},
            "middle east": {"middle east", "israel", "jordan", "lebanon",
                            "saudi arabia", "qatar", "uae", "turkey", "türkiye"}}

_LEVELS = {"bachelor": {"bachelor", "bsc", "b.sc", "beng", "ba", "undergraduate",
                        "bachelor's", "bs"},
           "master": {"master", "msc", "m.sc", "masters", "master's", "graduate",
                      "postgraduate", "ma", "meng"},
           "phd": {"phd", "doctorate", "doctoral", "dphil"}}


_MONTH_NAMES = "january|february|march|april|may|june|july|august|september|october|november|december"
_MONTH_NUMBERS = {m: i + 1 for i, m in enumerate(_MONTH_NAMES.split("|"))}


def norm_text(s: str) -> str:
    return " ".join(_WORD.findall((s or "").lower()))


def field_tokens(s: str) -> set[str]:
    t = norm_text(s)
    return {w for w in t.split()
            if w not in ("and", "of", "in", "the", "studies", "school")}


def field_relatedness(a: str, b: str) -> float:
    """0..1. Same controlled group (or equal text) => related; else 0.
    Multiple groups may match mildly (e.g. CS and statistics) — we keep it
    strict: same single group => 1.0, different groups => 0.0, equal => 1.0."""
    na, nb = norm_text(a), norm_text(b)
    if not na or not nb:
        return 0.0
    if na == nb or nb in na or na in nb:
        return 1.0
    ga = {i for i, g in enumerate(_FIELD_GROUPS) if _tokens_in(field_tokens(a), g, na)}
    gb = {i for i, g in enumerate(_FIELD_GROUPS) if _tokens_in(field_tokens(b), g, nb)}
    if ga & gb:
        return 1.0
    # adjacent groups (CS <-> AI/ML cluster; stats <-> AI/ML) map to partial
    adjacent = {(0, 1), (2, 1), (0, 2), (3, 0), (4, 0), (1, 5), (1, 6)}
    for x, y in adjacent:
        if (x in ga and y in gb) or (y in ga and x in gb):
            return 0.5
    return 0.0


def _phrases(full: str) -> set[str]:
    words = full.split()
    out = {" ".join(words[i:j]) for i in range(len(words))
           for j in range(i + 1, min(i + 4, len(words) + 1))}
    return out


def _tokens_in(tokens: set[str], group: set[str], full: str) -> bool:
    if any(t in group for t in tokens):
        return True
    return bool(_phrases(full) & group)


def month_year(text: str) -> tuple[int, int] | None:
    """Parse 'Month YYYY' (day-less) precision from text. Used only for
    order-of-magnitude date comparisons; exact dates still need days."""
    import re
    m = re.search(rf"({_MONTH_NAMES})[.,]?\s+(\d{{4}})", text or "", re.I)
    if not m:
        return None
    return int(m.group(2)), _MONTH_NUMBERS[m.group(1).lower()]


def level_of(text: str) -> str | None:
    t = norm_text(text)
    for level, names in _LEVELS.items():
        if any(n in t.split() or n in t for n in names):
            return level
    return None


def region_of(text: str) -> str | None:
    t = norm_text(text)
    for region, members in _REGIONS.items():
        if t in members or any(w in members for w in t.split() if len(w) > 3):
            return region
    return None


def country_in_region(country: str, region_or_countries: str) -> bool:
    c = norm_text(country)
    target = norm_text(region_or_countries)
    if not c or not target:
        return False
    target_region = region_of(target)
    if target_region and c in _REGIONS.get(target_region, set()):
        return True
    if c == target or c in target:
        return True
    return False


def country_excluded(country: str, allowed_text: str) -> bool:
    """True only when an explicit allow-list exists and the country is not on it."""
    allowed = norm_text(allowed_text)
    if "only" not in allowed and "citizens of" not in allowed:
        return False                       # not an explicit exclusion list
    return not country_in_region(country, allowed_text)


OPPORTUNITY_TYPES = {t.value for t in ObjectiveType}

COMPATIBLE_TYPES: dict[str, set[str]] = {
    "scholarship": {"scholarship", "fellowship", "grant"},
    "fellowship": {"fellowship", "scholarship", "grant"},
    "grant": {"grant", "scholarship", "fellowship"},
    "internship": {"internship", "research_position"},
    "research_position": {"research_position", "internship"},
    "job": {"job", "part_time_job"},
    "part_time_job": {"part_time_job", "job"},
    "degree_program": {"degree_program"},
    "training": {"training"},
    "competition": {"competition"},
    "other": set(),
}


_TYPE_KEYWORDS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("postdoc", "postdoctoral", "research assistant", "research fellow",
      "phd position", "lab assistant"), "research_position"),
    (("fellowship", "fellowships"), "fellowship"),
    (("scholarship", "scholarships", "bursary", "bursaries", "tuition grant",
      "tuition grants"), "scholarship"),
    (("grant", "grants"), "grant"),
    (("internship", "internships", "summer intern", "intern", "co op", "co-op",
      "traineeship"), "internship"),
    (("part time", "part-time"), "part_time_job"),
    (("master s programme", "masters programme", "msc in", "phd in", "master of",
      "degree program", "bachelor of", "postgraduate programme"), "degree_program"),
    (("training program", "training programme", "bootcamp", "short course", "workshop"),
     "training"),
    (("competition", "hackathon", "contest", "student challenge"),
     "competition"),
    (("junior engineer", "software engineer", "developer", "data analyst",
      "full time job", "employment opportunity", "hiring for"), "job"),
)


def _type_from_text(value: str) -> str | None:
    """Validated, theme-free type inference from explicit type text."""
    text = norm_text(value)
    if not text:
        return None
    if text in OPPORTUNITY_TYPES:
        return text
    for words, typ in _TYPE_KEYWORDS:
        if any(w in text for w in words):
            return typ
    if re.search(r"\bjobs?\b|\bcareers?\b|\bemployment\b", text):
        return "job"
    return None


def infer_opportunity_type(
    name: str = "",
    raw_details: str = "",
    found_in_queries: list[str] | None = None,
    claims: list | None = None,
    candidate_type: str | None = None,
) -> str | None:
    """Infer opportunity type using DQ5 evidence precedence.

    1. Explicit verified type claim. 2. Explicit discovery candidate type.
    3. The candidate's own name/raw text. 4. Query themes, as hints only.
    A query theme must never override stronger explicit/candidate evidence.
    """
    # 1. Verified claims (strongest evidence)
    if claims:
        for c in claims:
            cat = getattr(c, "category", None)
            field = getattr(c, "field", "")
            cat_val = getattr(cat, "value", str(cat)) if cat else ""
            if cat_val in ("program_type", "opportunity_type") or field in ("program_type", "opportunity_type"):
                val = norm_text(getattr(c, "value", "") or "")
                if any(w in val for w in ("scholarship", "bursary", "tuition grant")):
                    return "scholarship"
                if "grant" in val:
                    return "grant"
                if "fellowship" in val:
                    return "fellowship"
                if any(w in val for w in ("intern", "co op", "co-op", "trainee")):
                    return "internship"
                if "research" in val and any(w in val for w in ("fellow", "assistant", "postdoc", "position")):
                    return "research_position"
                if "part-time" in val or "part time" in val:
                    return "part_time_job"
                if any(w in val for w in ("job", "employment", "engineer", "developer", "full-time", "full time")):
                    return "job"
                if any(w in val for w in ("master", "phd", "degree", "postgraduate", "undergraduate", "bachelor")):
                    return "degree_program"
                if any(w in val for w in ("training", "bootcamp", "workshop", "short course")):
                    return "training"
                if any(w in val for w in ("competition", "hackathon", "contest", "challenge")):
                    return "competition"

    # 2. Explicit type supplied by discovery candidate data (DQ4 field).
    explicit = _type_from_text(candidate_type or "")
    if explicit:
        return explicit

    # 3. The candidate's own name/raw text — stronger than query context.
    full_text = norm_text(f"{name} {raw_details}")
    candidate_text_type = _type_from_text(full_text)
    if candidate_text_type:
        return candidate_text_type

    # 4. Query themes are contextual hints only when stronger evidence is absent.
    if found_in_queries:
        for q in found_in_queries:
            ql = q.lower()
            if ql.startswith("internship:") or ":internship" in ql:
                return "internship"
            if ql.startswith("scholarship:") or ":scholarship" in ql:
                return "scholarship"
            if ql.startswith("fellowship:") or ":fellowship" in ql:
                return "fellowship"
            if ql.startswith("research_position:") or ":research" in ql:
                return "research_position"
            if ql.startswith("part_time_job:") or ":part_time" in ql:
                return "part_time_job"
            if ql.startswith("job:") or ":job" in ql:
                return "job"
            if ql.startswith("grant:") or ":grant" in ql:
                return "grant"
            if ql.startswith("degree_program:") or ":degree" in ql:
                return "degree_program"
            if ql.startswith("training:") or ":training" in ql:
                return "training"
            if ql.startswith("competition:") or ":competition" in ql:
                return "competition"

    return None


def is_type_compatible(cand_type: str | None, target_type: str) -> bool:
    """Return True if cand_type is compatible with target_type."""
    if not cand_type or cand_type == "other" or target_type == "other":
        return True
    if cand_type == target_type:
        return True
    return cand_type in COMPATIBLE_TYPES.get(target_type, set())


def is_wrong_type(cand_type: str | None, active_objectives: list) -> bool:
    """Return True if cand_type is established and strictly contradicts all active objectives."""
    if not active_objectives or cand_type is None:
        return False
    if any(getattr(o, "type", "") == "other" for o in active_objectives):
        return False
    for o in active_objectives:
        otype = getattr(o, "type", "")
        if is_type_compatible(cand_type, otype):
            return False
    return True
