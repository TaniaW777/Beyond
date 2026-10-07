"""Phase 2B — query generation: SearchIntent -> targeted discovery queries.

Deterministic, auditable templates. Discovery, not ranking: queries deliberately
include lesser-known/institutional angles so famous programs don't dominate.
A conservative per-run cap (max_queries) is enforced; duplicate query strings
are impossible by construction (unique theme keys).
"""
from __future__ import annotations

import time

from ..schemas import SearchIntent

# theme key -> template. Placeholders: f=field, d=degree, g=geography, lvl=level.
TEMPLATES: dict[str, str] = {
    # A. broad opportunity discovery
    "broad": "fully funded {d} opportunities in {f} for international students",
    # B. lesser-known / non-famous discovery
    "lesser_known": "lesser-known {f} {d} scholarships beyond the most famous programs",
    # C. institutional / department-level funding
    "institutional": "university department scholarships assistantships {f} {d} funding",
    # D. fellowship / research (relevant to level/goals)
    "fellowship": "{lvl} fellowships research internships {f} {d} students",
    # E. geographic — ONLY when geography is explicitly supported
    "geographic": "{g} {f} {d} scholarships funding for international students",
    # F. funding-focused (esp. when full funding is an explicit constraint)
    "funding": "full scholarships covering tuition and living expenses {f} {d}",
    # G. targeted theme from actual gaps/goals (one per signal_to_explore)
    #    generated dynamically, keys: gap:<area>
}

DEFAULT_MAX_QUERIES = 4     # conservative per-run search budget (queries)


def _norm(s: str) -> str:
    return " ".join(s.split()).strip(" ,.").lower()


class QueryGenerator:
    def __init__(self, max_queries: int = DEFAULT_MAX_QUERIES):
        self.max_queries = max(1, max_queries)

    def generate(self, intent: SearchIntent) -> list[dict]:
        """Returns [{theme, query}] — ordered by priority, capped at max_queries,
        deduplicated by normalized query text. Every query's terms trace back
        to profile-established fields only."""
        f = intent.target_fields[0] if intent.target_fields else None
        d = intent.target_degree
        lvl = (intent.current_level or "").strip() or "graduate"

        built: list[tuple[str, str]] = []
        # priority order: funding first when it's an explicit constraint,
        # then broad, lesser-known, institutional, fellowship, geographic
        if intent.funding_requirement and f:
            built.append(("funding", TEMPLATES["funding"]))
        if f and d:
            built.append(("broad", TEMPLATES["broad"]))
        if f:
            built.append(("lesser_known", TEMPLATES["lesser_known"]))
        if f and d:
            built.append(("institutional", TEMPLATES["institutional"]))
        if f and d:
            built.append(("fellowship", TEMPLATES["fellowship"]))
        if intent.geography and f and d:
            built.append(("geographic", TEMPLATES["geographic"]))
        # G. targeted themes from meaningful gaps (e.g. publications -> research
        # funding angles) — only from the profile's own signals_to_explore
        for area in intent.signals_to_explore[:2]:
            if f:
                built.append((f"gap:{area}",
                              f"{f} {d} programs opportunities emphasizing {area} support"))

        queries, seen = [], set()
        for theme, tmpl in built:
            q = _norm(tmpl.format(f=f or "graduate", d=d or "degree",
                                  g=intent.geography or "", lvl=lvl))
            if q in seen:
                continue
            seen.add(q)
            queries.append({"theme": theme, "query": q})
            if len(queries) >= self.max_queries:
                break
        # sparse-profile fallback: no established field, but maybe a goal/degree —
        # still discover something honestly derived from the profile
        if not queries:
            seed = intent.primary_goal or d
            if seed:
                queries.append({"theme": "broad",
                                "query": _norm(f"fully funded {seed} opportunities for international students")})
        return queries
