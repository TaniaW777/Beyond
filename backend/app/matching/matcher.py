"""Phase 2D — requirement-vs-profile matcher.

Deterministic: no LLM anywhere in this module. Inputs are the Phase 2A
ProfileAnalysis and Phase 2C VerifiedOpportunity; outputs are RequirementMatch
rows per dimension. Core epistemic rule: missing information -> UNKNOWN,
never SUPPORTED and never a rejection. Verified claims are the source of
truth; UNVERIFIED/CONFLICTING/STALE claims downgrade confidence, never invent
support.
"""
from __future__ import annotations

from datetime import date
import re

from ..schemas import (Claim, ClaimCategory, ClaimStatus, ProfileAnalysis,
                       RequirementMatch, RequirementStatus, VerifiedOpportunity,
                       utcnow)
from ..verification.claims import parse_exact_date
from .normalize import (_UNFUNDED_EVIDENCE_RE, country_excluded, country_in_region,
                        field_relatedness, infer_opportunity_type, is_type_compatible,
                        is_wrong_type, level_of, month_year, norm_text,
                        profile_requires_funding, region_of)


def _claim_cat(c: Claim) -> ClaimCategory | None:
    if c.category is not None:
        return c.category
    try:
        return ClaimCategory(c.field)
    except ValueError:
        return None


def _claim(v: VerifiedOpportunity, *cats: ClaimCategory) -> Claim | None:
    for cat in cats:
        for c in v.claims:
            if _claim_cat(c) == cat:
                return c
    return None


def _claim_confidence(c: Claim) -> str:
    if c.status == ClaimStatus.VERIFIED:
        return "high"
    if c.status == ClaimStatus.UNVERIFIED:
        return "low"
    return "low"


def _goal_label(obj) -> str:
    """User-facing name of an objective, without its internal id (shown in
    report strategy text); the id stays in evidence_ids / objective_ids."""
    return f"{obj.type.replace('_', ' ')} goal"


def _row(category, requirement, status, explanation, profile_side=None,
         claim: Claim | None = None) -> RequirementMatch:
    return RequirementMatch(
        category=category, requirement=requirement or "(requirement value unavailable)",
        candidate_evidence=profile_side,
        opportunity_evidence=(claim.value if claim and claim.value else None),
        status=status, explanation=explanation,
        evidence_ids=(claim.evidence_ids if claim else []),
        confidence=_claim_confidence(claim) if claim else "low")


class RequirementMatcher:
    """One method per dimension; match() assembles all applicable rows."""

    def match(self, profile: ProfileAnalysis, v: VerifiedOpportunity,
              today: date | None = None) -> list[RequirementMatch]:
        today = today or utcnow().date()
        rows: list[RequirementMatch] = []
        rows.append(self.degree_level(profile, v))
        rows.append(self.field(profile, v))
        rows.append(self.funding(profile, v))
        rows.append(self.deadline(v, today))
        rows.append(self.citizenship(profile, v))
        rows.append(self.graduation_timing(profile, v))
        rows.append(self.academic_requirements(profile, v))
        rows.append(self.language(profile, v))
        rows.append(self.research(profile, v))
        rows.append(self.professional(profile, v))
        rows.append(self.leadership(profile, v))
        rows.append(self.career_direction(profile, v))
        rows.append(self.objective_alignment(profile, v))
        return rows

    # --- dimensions -------------------------------------------------------

    def degree_level(self, p: ProfileAnalysis, v: VerifiedOpportunity):
        claim = _claim(v, ClaimCategory.DEGREE_LEVEL) or _claim(v, ClaimCategory.PROGRAM_TYPE)
        target = p.search_signals.target_degree
        if claim is None and not target:
            return _row("degree_level", "no degree-level claim", RequirementStatus.NOT_APPLICABLE,
                        "neither side states a degree level")
        opp_level = level_of(claim.value or "") if (claim and claim.value) else None
        prof_level = level_of(target or "") if target else None
        if claim is None:
            return _row("degree_level", "opportunity degree level not established",
                        RequirementStatus.UNKNOWN,
                        "profile targets a degree but the opportunity's level is not verified",
                        profile_side=target)
        if prof_level is None:
            return _row("degree_level", claim.value, RequirementStatus.UNKNOWN,
                        "profile does not state a target degree level",
                        claim=claim, profile_side=target)
        if opp_level is None:
            return _row("degree_level", "degree level not parseable from claim",
                        RequirementStatus.UNKNOWN,
                        "opportunity claim does not establish a comparable level",
                        claim=claim, profile_side=target)
        if opp_level == prof_level:
            return _row("degree_level", claim.value, RequirementStatus.SUPPORTED,
                        f"opportunity level ({opp_level}) equals target level ({prof_level})",
                        claim=claim, profile_side=target)
        if opp_level == "master" and prof_level == "bachelor":
            # a bachelor's student targeting master's-level opportunities is the
            # normal Beyond case: partial (completion still required)
            return _row("degree_level", claim.value, RequirementStatus.PARTIAL,
                        "applicant is a bachelor's student; master's-level opportunity "
                        "requires the completed bachelor's degree first",
                        claim=claim, profile_side=target)
        return _row("degree_level", claim.value, RequirementStatus.CONTRADICTED,
                    f"opportunity requires {opp_level}; profile indicates {prof_level}",
                    claim=claim, profile_side=target)

    def field(self, p: ProfileAnalysis, v: VerifiedOpportunity):
        claim = _claim(v, ClaimCategory.FIELD)
        target = p.search_signals.target_field
        current = p.search_signals.current_field
        if claim is None:
            return _row("field", "no verified field claim",
                        RequirementStatus.UNKNOWN,
                        "opportunity field not established by verification")
        if not target and not current:
            return _row("field", claim.value, RequirementStatus.UNKNOWN,
                        "profile establishes no target/current field",
                        claim=claim)
        rel = max(field_relatedness(target or "", claim.value or ""),
                  field_relatedness(current or "", claim.value or ""))
        if rel >= 1.0:
            status = RequirementStatus.SUPPORTED
            expl = f"opportunity field '{claim.value}' is in the same field group as the profile"
        elif rel >= 0.5:
            status = RequirementStatus.PARTIAL
            expl = f"opportunity field '{claim.value}' is adjacent (related group) to the profile field"
        else:
            status = RequirementStatus.CONTRADICTED
            expl = (f"opportunity field '{claim.value}' is in an unrelated field group "
                    "— a mention of AI does not bridge unrelated disciplines")
        return _row("field", claim.value, status, expl, claim=claim,
                    profile_side=target or current)

    def funding(self, p: ProfileAnalysis, v: VerifiedOpportunity):
        opp_type = infer_opportunity_type(
            name=v.candidate.name,
            raw_details=v.candidate.raw_details or "",
            found_in_queries=v.candidate.found_in_queries,
            claims=v.claims,
            candidate_type=v.candidate.opportunity_type,
        )
        if opp_type in ("job", "part_time_job", "internship"):
            return _row("funding", "compensation/salary (not scholarship funding)",
                        RequirementStatus.NOT_APPLICABLE,
                        "funding coverage is not applicable to employment/internship opportunities — compensation applies")
        claim = _claim(v, ClaimCategory.FUNDING) or _claim(v, ClaimCategory.FUNDING_SCOPE)
        needs_funding = profile_requires_funding(p)
        if claim is None:
            status = RequirementStatus.UNKNOWN
            expl = "no verified funding claim — funding remains unknown"
        elif claim.status == ClaimStatus.CONFLICTING:
            status = RequirementStatus.UNKNOWN
            expl = "funding evidence conflicts between sources — uncertainty preserved"
        else:
            val = norm_text((claim.value or "") + " " + (claim.quote or ""))
            has_full = bool(re.search(
                r"\bfull(?:y)?[ -]?fund(?:ed|ing)\b|\bfull\s+(?:scholarship|tuition|fellowship|grant)\b",
                val,
            ))
            has_unfunded = bool(_UNFUNDED_EVIDENCE_RE.search(val))
            if has_unfunded and has_full:
                status = RequirementStatus.UNKNOWN
                expl = "funding evidence contains conflicting funded and self-funded wording"
            elif has_unfunded:
                if needs_funding:
                    status = RequirementStatus.CONTRADICTED
                    expl = "verified evidence indicates self-funded or unfunded opportunity while funding is required"
                else:
                    status = RequirementStatus.UNKNOWN
                    expl = "verified evidence indicates self-funded or unfunded opportunity (profile does not state funding as a hard requirement)"
            elif has_full:
                status = RequirementStatus.SUPPORTED
                expl = "verified evidence indicates full funding (coverage wording explicit)"
            elif any(w in val for w in ("tuition", "stipend", "living", "travel",
                                        "accommodation", "allowance")):
                status = RequirementStatus.PARTIAL
                expl = "verified evidence indicates partial coverage components"
            elif "scholarship" in val or "funding" in val or "award" in val:
                status = RequirementStatus.PARTIAL
                expl = "funding/scholarship language present but coverage unspecified"
            else:
                status = RequirementStatus.UNKNOWN
                expl = "funding claim wording does not establish coverage"
        if not needs_funding and status in (RequirementStatus.SUPPORTED, RequirementStatus.PARTIAL):
            expl += " (profile does not state funding as a hard requirement)"
        return _row("funding", (claim.value if claim and claim.value else "funding coverage"),
                    status, expl, claim=claim,
                    profile_side="funding required" if needs_funding else None)

    def deadline(self, v: VerifiedOpportunity, today: date):
        claim = _claim(v, ClaimCategory.DEADLINE)
        if claim is None or claim.status == ClaimStatus.NOT_FOUND:
            return _row("deadline", "no deadline claim",
                        RequirementStatus.UNKNOWN,
                        "application deadline not established")
        if claim.status == ClaimStatus.CONFLICTING:
            return _row("deadline", "conflicting deadline evidence",
                        RequirementStatus.UNKNOWN,
                        "sources state different deadlines — never silently resolved",
                        claim=claim)
        exact = parse_exact_date(claim.value or "") or parse_exact_date(claim.quote or "")
        if claim.status == ClaimStatus.STALE or (exact and exact < today):
            return _row("deadline", claim.value, RequirementStatus.CONTRADICTED,
                        "deadline evidence belongs to a previous cycle — NOT treated "
                        "as an active opportunity; useful as a future-cycle preparation "
                        "target only (next-cycle date never inferred)",
                        claim=claim)
        if exact and exact >= today:
            return _row("deadline", claim.value, RequirementStatus.SUPPORTED,
                        f"verified deadline {exact.isoformat()} is ahead — actionable",
                        claim=claim)
        return _row("deadline", claim.value, RequirementStatus.UNKNOWN,
                    "no exact future date established from evidence",
                    claim=claim)

    def citizenship(self, p: ProfileAnalysis, v: VerifiedOpportunity):
        claim = (_claim(v, ClaimCategory.CITIZENSHIP_ELIGIBILITY)
                 or _claim(v, ClaimCategory.ELIGIBILITY))
        country = p.search_signals.geography or _profile_country(p)
        if claim is None:
            return _row("citizenship_eligibility", "no eligibility claim",
                        RequirementStatus.UNKNOWN,
                        "opportunity states no verified eligibility rule")
        if not country:
            return _row("citizenship_eligibility", claim.value,
                        RequirementStatus.UNKNOWN,
                        "profile contains no country/nationality information — "
                        "never inferred from university, language or name",
                        claim=claim)
        val = norm_text((claim.value or "") + " " + (claim.quote or ""))
        if country_excluded(country, claim.value):
            return _row("citizenship_eligibility", claim.value,
                        RequirementStatus.CONTRADICTED,
                        f"explicit eligibility list appears to exclude {country}",
                        claim=claim, profile_side=country)
        if country_in_region(country, claim.value) or region_of(claim.value):
            region = region_of(claim.value)
            if region is None or country_in_region(country, claim.value):
                return _row("citizenship_eligibility", claim.value,
                            RequirementStatus.SUPPORTED,
                            f"profile country ({country}) appears within the stated "
                            "eligibility scope — exact rules should still be confirmed",
                            claim=claim, profile_side=country)
        return _row("citizenship_eligibility", claim.value,
                    RequirementStatus.UNKNOWN,
                    "eligibility scope could not be compared deterministically "
                    "with the profile's country information",
                    claim=claim, profile_side=country)

    def graduation_timing(self, p: ProfileAnalysis, v: VerifiedOpportunity):
        claim = (_claim(v, ClaimCategory.ACADEMIC_REQUIREMENTS)
                 or _claim(v, ClaimCategory.ELIGIBILITY))
        grad = p.search_signals.expected_graduation
        if not grad:
            return _row("graduation_timing", "expected graduation not established",
                        RequirementStatus.UNKNOWN,
                        "profile has no expected graduation date")
        grad_date = parse_exact_date(grad) or month_year(grad)
        req_date = ((parse_exact_date(claim.value or "")
                     or parse_exact_date(claim.quote or "")
                     or month_year(claim.value or "")
                     or month_year(claim.quote or "")) if claim else None)
        if claim is None or req_date is None:
            return _row("graduation_timing", "no dated academic requirement",
                        RequirementStatus.UNKNOWN,
                        f"expected graduation {grad} cannot be compared: opportunity "
                        "carries no dated requirement",
                        profile_side=grad, claim=claim)
        def _key(d):
            if isinstance(d, tuple):
                return (d[0], d[1], 15)      # month-year precision
            return (d.year, d.month, d.day)
        if grad_date and _key(grad_date) <= _key(req_date):
            return _row("graduation_timing", claim.value, RequirementStatus.SUPPORTED,
                        f"expected graduation ({grad}) precedes the required timing "
                        f"({req_date})",
                        profile_side=grad, claim=claim)
        if grad_date:
            return _row("graduation_timing", claim.value, RequirementStatus.CONTRADICTED,
                        f"expected graduation ({grad}) is after the required timing "
                        f"({req_date})",
                        profile_side=grad, claim=claim)
        return _row("graduation_timing", claim.value, RequirementStatus.UNKNOWN,
                    "graduation timing could not be parsed to exact dates on both sides",
                    profile_side=grad, claim=claim)

    def academic_requirements(self, p: ProfileAnalysis, v: VerifiedOpportunity):
        claim = _claim(v, ClaimCategory.ACADEMIC_REQUIREMENTS)
        if claim is None:
            return _row("academic_requirements", "no academic requirement claim",
                        RequirementStatus.UNKNOWN,
                        "opportunity's academic requirements not established")
        ev = [e for e in p.user_evidence if e.kind in ("graduation_date", "other", "experience")]
        background = "; ".join(e.value for e in ev)[:200] or None
        if not background:
            return _row("academic_requirements", claim.value,
                        RequirementStatus.UNKNOWN,
                        "no academic background evidence in profile",
                        claim=claim)
        req = norm_text(claim.value)
        if "bsc" in req or "bachelor" in req or "stem" in req:
            cs = p.search_signals.current_field or ""
            if field_relatedness(cs, "computer science") >= 1.0 or "stem" in req:
                return _row("academic_requirements", claim.value,
                            RequirementStatus.SUPPORTED,
                            "profile shows a STEM/CS bachelor-level background "
                            "consistent with the stated requirement",
                            claim=claim, profile_side=background)
        return _row("academic_requirements", claim.value,
                    RequirementStatus.UNKNOWN,
                    "academic requirement could not be deterministically compared "
                    "with the available background evidence",
                    claim=claim, profile_side=background)

    def language(self, p: ProfileAnalysis, v: VerifiedOpportunity):
        claim = _claim(v, ClaimCategory.LANGUAGE_REQUIREMENTS)
        langs = [e for e in p.user_evidence if e.kind == "language"]
        if claim is None:
            return _row("language_requirements", "no language requirement claim",
                        RequirementStatus.UNKNOWN,
                        "language requirements not established")
        if not langs:
            return _row("language_requirements", claim.value,
                        RequirementStatus.UNKNOWN,
                        "profile carries no language evidence",
                        claim=claim)
        have = norm_text(" ".join(e.value for e in langs))
        want = norm_text(claim.value)
        if want.split() and want.split()[0] in have:
            return _row("language_requirements", claim.value,
                        RequirementStatus.SUPPORTED,
                        "profile explicitly evidences the required language",
                        claim=claim, profile_side=have)
        return _row("language_requirements", claim.value,
                    RequirementStatus.UNKNOWN,
                    "required language not directly evidenced in profile",
                    claim=claim, profile_side=have)

    def research(self, p: ProfileAnalysis, v: VerifiedOpportunity):
        claim = _claim(v, ClaimCategory.PROGRAM_TYPE)
        has_research = any("research" in norm_text(e.value) for e in p.user_evidence)
        if claim is None or "research" not in norm_text(claim.value or ""):
            return _row("research", "no research emphasis detected",
                        RequirementStatus.NOT_APPLICABLE,
                        "opportunity carries no verified research emphasis")
        if has_research:
            return _row("research", claim.value, RequirementStatus.SUPPORTED,
                        "profile contains explicit research evidence",
                        claim=claim)
        gap = next((g for g in p.profile_gaps if "research" in norm_text(g.area)
                    or "publication" in norm_text(g.area)), None)
        if gap:
            return _row("research", claim.value, RequirementStatus.CONTRADICTED,
                        f"profile analysis itself flags '{gap.area}' as a gap "
                        f"({gap.why_it_matters})",
                        claim=claim)
        return _row("research", claim.value, RequirementStatus.UNKNOWN,
                    "no research evidence either way in the profile",
                    claim=claim)

    def professional(self, p: ProfileAnalysis, v: VerifiedOpportunity):
        exp = [e for e in p.user_evidence if e.kind == "experience"]
        claim = _claim(v, ClaimCategory.ELIGIBILITY)
        req_exp = claim and ("experience" in norm_text(claim.value or ""))
        if not req_exp:
            return _row("professional_experience", "no experience requirement",
                        RequirementStatus.NOT_APPLICABLE,
                        "no verified experience requirement")
        if exp:
            return _row("professional_experience", claim.value,
                        RequirementStatus.PARTIAL,
                        "profile shows experience evidence; requirement wording "
                        "does not allow exact comparison",
                        claim=claim,
                        profile_side="; ".join(e.value for e in exp)[:150])
        return _row("professional_experience", claim.value,
                    RequirementStatus.UNKNOWN,
                    "experience required but profile has no work/internship evidence",
                    claim=claim)

    def leadership(self, p: ProfileAnalysis, v: VerifiedOpportunity):
        lead = [e for e in p.user_evidence if "lead" in norm_text(e.value)
                or "mentor" in norm_text(e.value) or "community" in norm_text(e.value)]
        val = " ".join(norm_text(c.value or "") for c in v.claims)
        if not any(w in val for w in ("leadership", "community", "impact",
                                      "outreach", "social")):
            return _row("leadership_impact", "no leadership emphasis detected",
                        RequirementStatus.NOT_APPLICABLE,
                        "opportunity carries no verified leadership/impact emphasis")
        if lead:
            return _row("leadership_impact", "leadership/community valued",
                        RequirementStatus.SUPPORTED,
                        "profile contains explicit leadership/community evidence",
                        profile_side="; ".join(e.value for e in lead)[:150])
        return _row("leadership_impact", "leadership/community valued",
                    RequirementStatus.UNKNOWN,
                    "absence of leadership evidence is not evidence of absence — "
                    "unknown, not rejected")

    def career_direction(self, p: ProfileAnalysis, v: VerifiedOpportunity):
        cd = p.career_direction
        target = cd.target_direction if cd else None
        field_claim = _claim(v, ClaimCategory.FIELD)
        if not target:
            return _row("career_direction", "career direction not established",
                        RequirementStatus.UNKNOWN,
                        "profile establishes no target direction")
        if field_claim is None:
            return _row("career_direction", "no field claim",
                        RequirementStatus.UNKNOWN,
                        "opportunity field not verified; cannot assess alignment",
                        profile_side=target)
        rel = field_relatedness(target, field_claim.value or "")
        if rel >= 1.0:
            return _row("career_direction", field_claim.value,
                        RequirementStatus.SUPPORTED,
                        f"stated direction aligns with '{field_claim.value}'",
                        claim=field_claim, profile_side=target)
        if rel >= 0.5:
            return _row("career_direction", field_claim.value,
                        RequirementStatus.PARTIAL,
                        f"stated direction is adjacent to '{field_claim.value}'",
                        claim=field_claim, profile_side=target)
        return _row("career_direction", field_claim.value,
                    RequirementStatus.CONTRADICTED,
                    f"stated direction does not align with '{field_claim.value}'",
                    claim=field_claim, profile_side=target)

    def objective_alignment(self, p: ProfileAnalysis, v: VerifiedOpportunity) -> RequirementMatch:
        objectives = p.search_signals.objectives
        if not objectives:
            return _row("objective_alignment", "no specific objectives extracted",
                        RequirementStatus.NOT_APPLICABLE,
                        "profile has no specific extracted objectives")

        opp_type = infer_opportunity_type(
            name=v.candidate.name,
            raw_details=v.candidate.raw_details or "",
            found_in_queries=v.candidate.found_in_queries,
            claims=v.claims,
            candidate_type=v.candidate.opportunity_type,
        )

        active_objs = [o for o in objectives if o.horizon == "now"] or objectives

        if any(o.type == "other" for o in active_objs):
            return _row("objective_alignment", "broad/general objective",
                        RequirementStatus.SUPPORTED,
                        "profile objective allows broad/general opportunities",
                        profile_side="other")

        if opp_type is None:
            return _row("objective_alignment", "opportunity type unverified",
                        RequirementStatus.UNKNOWN,
                        "opportunity type could not be established from verified claims or discovery evidence",
                        profile_side="; ".join(_goal_label(o) for o in active_objs))

        # Check for matching/compatible objective
        funding_req = p.search_signals.funding_requirement or next(
            (c.value for c in p.constraints if c.kind.value == "funding_requirement" and c.explicitly_stated),
            None,
        )
        claim_bits = [
            f"{c.value or ''} {c.quote or ''}"
            for c in v.claims
            if _claim_cat(c) in (
                ClaimCategory.PROGRAM_TYPE,
                ClaimCategory.OPPORTUNITY_TYPE,
                ClaimCategory.DEGREE_LEVEL,
                ClaimCategory.FUNDING,
                ClaimCategory.FUNDING_SCOPE,
                ClaimCategory.COMPENSATION,
                ClaimCategory.TUITION_COVERAGE,
                ClaimCategory.LIVING_SUPPORT,
            )
        ]
        cand_text = " ".join([
            v.candidate.name or "",
            v.candidate.raw_details or "",
            v.candidate.compensation_text or "",
            *claim_bits,
        ])
        matching_obj = None
        for obj in active_objs:
            if is_type_compatible(
                opp_type,
                obj.type,
                objective=obj,
                funding_requirement=funding_req,
                target_degree=p.search_signals.target_degree,
                candidate_text=cand_text,
            ):
                matching_obj = obj
                break

        if matching_obj is None:
            req_types = ", ".join(o.type for o in active_objs)
            return _row("objective_alignment", f"opportunity type: {opp_type}",
                        RequirementStatus.CONTRADICTED,
                        f"opportunity type '{opp_type}' does not match requested objective type(s): {req_types}",
                        profile_side="; ".join(_goal_label(o) for o in active_objs),
                        claim=_claim(v, ClaimCategory.PROGRAM_TYPE))

        obj = matching_obj
        status = RequirementStatus.SUPPORTED
        # user-facing wording (rationale, strengths): no internal objective id;
        # the id stays in evidence_ids / OpportunityMatch.objective_ids
        opp_label, goal_label = opp_type.replace("_", " "), obj.type.replace("_", " ")
        article = "an" if opp_label[:1] in "aeiou" else "a"
        expl_parts = [f"this is {article} {opp_label}, which matches your {goal_label} goal"]

        if opp_type != obj.type:
            status = RequirementStatus.PARTIAL
            expl_parts = [f"this is {article} {opp_label}, which is compatible with your {goal_label} goal"]

        # Check field alignment if objective has specific field
        if obj.field:
            field_claim = _claim(v, ClaimCategory.FIELD)
            if field_claim and field_claim.value:
                rel = field_relatedness(obj.field, field_claim.value)
                if rel >= 1.0:
                    expl_parts.append(f"field aligns with objective field '{obj.field}'")
                elif rel >= 0.5:
                    status = RequirementStatus.PARTIAL
                    expl_parts.append(f"field is adjacent to objective field '{obj.field}'")
                else:
                    status = RequirementStatus.PARTIAL
                    expl_parts.append(f"field '{field_claim.value}' differs from objective field '{obj.field}'")

        # Check academic level alignment if objective has specific level
        if obj.level:
            deg_claim = _claim(v, ClaimCategory.DEGREE_LEVEL) or _claim(v, ClaimCategory.PROGRAM_TYPE)
            if deg_claim and deg_claim.value:
                opp_lvl = level_of(deg_claim.value)
                obj_lvl = level_of(obj.level)
                if opp_lvl and obj_lvl and opp_lvl != obj_lvl:
                    status = RequirementStatus.PARTIAL
                    expl_parts.append(f"opportunity level ({opp_lvl}) differs from objective level ({obj_lvl})")

        # Check compensation preference strictly from VERIFIED claims (never raw_details)
        if obj.compensation in ("paid", "unpaid"):
            comp_claim = (
                _claim(v, ClaimCategory.COMPENSATION, ClaimCategory.FUNDING, ClaimCategory.FUNDING_SCOPE)
            )
            verified_texts = [
                norm_text(f"{c.value or ''} {c.quote or ''}")
                for c in v.claims
                if c.status == ClaimStatus.VERIFIED
                and _claim_cat(c) in (ClaimCategory.COMPENSATION, ClaimCategory.FUNDING, ClaimCategory.FUNDING_SCOPE)
            ]
            verified_blob = " ".join(t for t in verified_texts if t)
            is_unpaid = bool(re.search(r"\bunpaid\b|\bnon[- ]paid\b|\bno (?:pay|salary|stipend)\b|\bvolunteer\b", verified_blob))
            is_paid = bool(re.search(r"\bpaid\b|\bstipend\b|\bsalary\b|\bhourly wage\b|\bremunerated\b|\ballowance\b", verified_blob))
            if comp_claim and comp_claim.status == ClaimStatus.VERIFIED and verified_blob:
                if obj.compensation == "paid" and is_unpaid and not is_paid:
                    status = RequirementStatus.CONTRADICTED
                    expl_parts.append("verified compensation evidence indicates unpaid while objective requests paid")
                elif obj.compensation == "paid" and is_paid and not is_unpaid:
                    expl_parts.append("verified compensation confirms paid support")
                elif obj.compensation == "unpaid" and is_paid and not is_unpaid:
                    status = RequirementStatus.CONTRADICTED
                    expl_parts.append("verified compensation evidence indicates paid-only role while objective specifies unpaid")

        row = _row("objective_alignment", f"objective: {obj.type}",
                   status, "; ".join(expl_parts),
                   profile_side=_goal_label(obj),
                   claim=_claim(v, ClaimCategory.OPPORTUNITY_TYPE, ClaimCategory.PROGRAM_TYPE))
        row.evidence_ids = [obj.id]
        return row


def _profile_country(p: ProfileAnalysis) -> str | None:
    for c in p.constraints:
        if c.kind.value in ("geographic_preference", "other") and c.explicitly_stated:
            v = norm_text(c.value)
            for token in v.split():
                if region_of(token) or len(token) > 3:
                    return c.value if c.value else token
    return None
