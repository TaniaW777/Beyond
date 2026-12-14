"""Phase 2B — query generation: SearchIntent -> targeted discovery queries.

Deterministic, auditable templates. Discovery, not ranking: queries deliberately
include lesser-known/institutional angles so famous programs don't dominate.
A conservative per-run cap (max_queries) is enforced; duplicate query strings
are impossible by construction (unique theme keys).

DQ2: Objective-aware query generation supporting multi-objective intake, fair
round-robin slot allocation, strict exclusion of future aspirations from search
slots, preservation of unsearched objectives, and elimination of literal "None".
"""
from __future__ import annotations

from ..matching.normalize import has_funded_graduate_intent
from ..schemas import Objective, SearchIntent

# Legacy theme key -> template. Placeholders: f=field, d=degree, g=geography, lvl=level.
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

# DQ2: Objective-specific template families
OBJECTIVE_TEMPLATES: dict[str, list[tuple[str, str]]] = {
    "internship": [
        ("internship:direct", "{comp} {field} internship {geo}"),
        ("internship:opportunities", "{field} intern opportunities {level} {geo}"),
        ("internship:roles", "industry research {field} internships {geo}"),
        ("internship:programs", "summer semester {field} internships {geo}"),
    ],
    "job": [
        ("job:entry", "{comp} {field} entry level jobs {geo}"),
        ("job:roles", "{field} junior positions roles {geo}"),
        ("job:opportunities", "graduate employment opportunities {field} {geo}"),
        ("job:openings", "{comp} {field} career openings {geo}"),
    ],
    "part_time_job": [
        ("part_time:jobs", "part-time {field} student jobs {geo}"),
        ("part_time:positions", "flexible student positions {field} {geo}"),
        ("part_time:campus", "student employment {field} {geo}"),
        ("part_time:work", "part-time work {field} {geo}"),
    ],
    "scholarship": [
        ("scholarship:funded", "fully funded {level} scholarships in {field} {geo}"),
        ("scholarship:merit", "{field} scholarships international students {geo}"),
        ("scholarship:tuition", "tuition and living stipend scholarships {field} {geo}"),
        ("scholarship:lesser_known", "lesser-known {field} scholarships beyond famous programs {geo}"),
    ],
    "fellowship": [
        ("fellowship:primary", "{level} fellowships funding in {field} {geo}"),
        ("fellowship:research", "research fellowships in {field} {geo}"),
        ("fellowship:graduate", "graduate postgraduate fellowships {field} {geo}"),
        ("fellowship:programs", "prestigious fellowships in {field} {geo}"),
    ],
    "research_position": [
        ("research:assistantship", "{level} research assistantships in {field} {geo}"),
        ("research:funded", "funded academic research positions {field} {geo}"),
        ("research:lab", "laboratory research opportunities {field} {geo}"),
        ("research:positions", "postgraduate research positions in {field} {geo}"),
    ],
    "degree_program": [
        ("degree:programs", "{level} degree programs in {field} {geo}"),
        ("degree:admissions", "university {level} admissions in {field} {geo}"),
        ("degree:opportunities", "university {level} degree opportunities {field} {geo}"),
    ],
    "degree_program_funded": [
        ("degree:funded", "fully funded {level} programs in {field} {geo}"),
        ("degree:assistantships", "{level} degree assistantships in {field} {geo}"),
        ("degree:admissions", "graduate admissions with funding {field} {geo}"),
        ("degree:opportunities", "university graduate degree opportunities {field} {geo}"),
    ],
    "grant": [
        ("grant:primary", "project grants funding awards in {field} {geo}"),
        ("grant:research", "research grants for {level} in {field} {geo}"),
        ("grant:funding", "innovation and research grant funding {field} {geo}"),
    ],
    "training": [
        ("training:programs", "{field} training programs courses {geo}"),
        ("training:workshops", "{field} workshops bootcamps skills {geo}"),
    ],
    "competition": [
        ("competition:contests", "{field} competitions challenges awards {geo}"),
        ("competition:hackathons", "{field} hackathons prizes student contests {geo}"),
    ],
    "other": [
        ("other:opportunities", "{comp} {field} opportunities programs {geo}"),
        ("other:development", "professional development funding in {field} {geo}"),
    ],
}

DEFAULT_MAX_QUERIES = 4     # conservative per-run search budget (queries)


def _clean_query(s: str) -> str:
    """Normalize query text: lowercase, single spaces, strip punctuation,
    and strictly eliminate literal 'none' or 'null' words."""
    words = [w for w in s.split() if w.lower() not in ("none", "null")]
    return " ".join(words).strip(" ,.").lower()


class QueryGenerator:
    def __init__(self, max_queries: int = DEFAULT_MAX_QUERIES):
        self.max_queries = max(1, max_queries)

    def generate(self, intent: SearchIntent) -> list[dict]:
        """Returns [{theme, query}] — ordered by priority, capped at max_queries,
        deduplicated by normalized query text. Every query's terms trace back
        to profile-established fields only.

        If intent has objectives, allocates query slots fairly round-robin among
        active (horizon == 'now') objectives, preserving unsearched objectives.
        If no objectives exist, maintains legacy template behavior with bug fixes.
        """
        # DQ1/DQ2: Check for structured objectives
        raw_objectives = getattr(intent, "objectives", None) or []
        immediate_objs = [
            obj for obj in raw_objectives
            if getattr(obj, "horizon", "now") == "now"
        ]
        later_objs = [
            obj for obj in raw_objectives
            if getattr(obj, "horizon", "now") != "now"
        ]

        # Ensure later objectives are recorded in unsearched_objectives
        if later_objs:
            existing_unsearched_ids = {
                u.id for u in getattr(intent, "unsearched_objectives", [])
            }
            for obj in later_objs:
                if obj.id not in existing_unsearched_ids:
                    intent.unsearched_objectives.append(obj)
                    existing_unsearched_ids.add(obj.id)

        if immediate_objs:
            return self._generate_for_objectives(intent, immediate_objs)

        return self._generate_legacy(intent)

    def _generate_for_objectives(
        self,
        intent: SearchIntent,
        immediate_objs: list[Objective],
    ) -> list[dict]:
        """Generate queries for active immediate objectives using round-robin allocation."""
        # Build candidate queries list for each active objective
        cand_queries_by_obj: list[list[tuple[str, str]]] = []
        for obj in immediate_objs:
            cand_queries_by_obj.append(self._build_candidate_queries(intent, obj))

        queries: list[dict] = []
        seen_texts: set[str] = set()
        served_obj_ids: set[str] = set()

        ptrs = [0] * len(immediate_objs)
        max_q = self.max_queries

        # Fair round-robin allocation
        while len(queries) < max_q:
            progress = False
            for i, obj in enumerate(immediate_objs):
                if len(queries) >= max_q:
                    break
                while ptrs[i] < len(cand_queries_by_obj[i]):
                    theme, q_text = cand_queries_by_obj[i][ptrs[i]]
                    ptrs[i] += 1
                    cleaned = _clean_query(q_text)
                    if cleaned and cleaned not in seen_texts:
                        seen_texts.add(cleaned)
                        queries.append({"theme": theme, "query": cleaned, "objective_id": obj.id})
                        served_obj_ids.add(obj.id)
                        progress = True
                        break
            if not progress:
                break

        # Record any immediate objectives that could not get a query slot
        existing_unsearched_ids = {
            u.id for u in getattr(intent, "unsearched_objectives", [])
        }
        for obj in immediate_objs:
            if obj.id not in served_obj_ids and obj.id not in existing_unsearched_ids:
                intent.unsearched_objectives.append(obj)
                existing_unsearched_ids.add(obj.id)

        return queries

    def _build_candidate_queries(
        self,
        intent: SearchIntent,
        obj: Objective,
    ) -> list[tuple[str, str]]:
        """Construct candidate (theme, query) pairs for a single objective."""
        field = (
            obj.field
            or (intent.target_fields[0] if intent.target_fields else "")
            or (intent.primary_goal or "")
        ).strip()

        level = (
            obj.level
            or intent.target_degree
            or intent.current_level
            or ""
        ).strip()

        geo = (obj.geography or intent.geography or "").strip()

        # Compensation handling: scholarship-style "fully funded" applies only
        # to funding-bearing academic/grant objectives, never to jobs or internships.
        comp = ""
        if obj.compensation == "paid":
            comp = "paid"
        elif obj.compensation == "unpaid":
            comp = ""
        elif intent.funding_requirement and obj.type in (
            "scholarship", "fellowship", "degree_program", "grant"
        ):
            comp = "fully funded"

        # Lookup template family (conditional funded-graduate family for degree_program)
        if obj.type == "degree_program" and has_funded_graduate_intent(
            obj,
            funding_requirement=intent.funding_requirement,
            target_degree=intent.target_degree,
        ):
            family = OBJECTIVE_TEMPLATES["degree_program_funded"]
        else:
            family = OBJECTIVE_TEMPLATES.get(obj.type, OBJECTIVE_TEMPLATES["other"])

        candidates: list[tuple[str, str]] = []
        for theme_suffix, tmpl in family:
            theme = theme_suffix if ":" in theme_suffix else f"{obj.type}:{theme_suffix}"
            rendered = tmpl.format(
                field=field or "graduate",
                level=level or "degree",
                geo=geo,
                comp=comp,
            )
            candidates.append((theme, rendered))

        return candidates

    def _generate_legacy(self, intent: SearchIntent) -> list[dict]:
        """Legacy template-based query generation when no structured objectives exist."""
        f = intent.target_fields[0] if intent.target_fields else None
        d = intent.target_degree
        lvl = (intent.current_level or "").strip() or "graduate"

        built: list[tuple[str, str]] = []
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

        # G. targeted themes from meaningful gaps
        d_term = d or "degree"
        for area in intent.signals_to_explore[:2]:
            if f:
                built.append(
                    (f"gap:{area}", f"{f} {d_term} programs opportunities emphasizing {area} support")
                )

        queries: list[dict] = []
        seen: set[str] = set()
        for theme, tmpl in built:
            q = _clean_query(
                tmpl.format(
                    f=f or "graduate",
                    d=d or "degree",
                    g=intent.geography or "",
                    lvl=lvl,
                )
            )
            if q in seen:
                continue
            seen.add(q)
            queries.append({"theme": theme, "query": q})
            if len(queries) >= self.max_queries:
                break

        # sparse-profile fallback: no established field, but maybe a goal/degree
        if not queries:
            seed = intent.primary_goal or d
            if seed:
                queries.append({
                    "theme": "broad",
                    "query": _clean_query(f"fully funded {seed} opportunities for international students"),
                })

        return queries
