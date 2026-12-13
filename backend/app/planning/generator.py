"""Phase 2F — Strategic Action Plan generator.

Deterministic (no LLM, no discovery, no verification, no ranking). Consumes
ProfileAnalysis (2A), VerifiedOpportunity (2C), OpportunityMatch (2D) and the
OpportunityReport (2E) and produces a prioritized execution plan.

Epistemic rules:
- advice is never presented as an official requirement (PrepItem distinguishes);
- unknowns become verification actions, never deficiency claims;
- stale deadlines produce cycle-monitoring actions, never future dates;
- the 2D ranking is authoritative — 2F adds action priorities, not scores;
- DQ5: only strong targets produce application-preparation actions. Weak and
  moderate entries stay visible in the report but are not application advice.
"""
from __future__ import annotations

from ..matching.scoring import is_strong_target
from ..schemas import (ActionPriority, GapAction, NetworkingAction,
                       OpportunityReport, PlanAction, PlanOverview,
                       PortfolioAction, PrepItem, ProfileAnalysis,
                       SkillAction, StrategicActionPlan, SuccessMetric,
                       OpportunityNextSteps, VerificationReminder, utcnow)


def _is_strong_entry(e) -> bool:
    """DQ5: a report entry that satisfies the shared strong-target policy.

    ReportEntry.strengths comes from the SUPPORTED requirement rows, so it is
    the entry-level equivalent of `has_supported`. Wrong-type matches were
    already excluded from report entries by 2E, never reintroduced here.
    """
    return is_strong_target(
        compatibility_score=e.compatibility_score,
        confidence_score=e.confidence_score,
        has_supported=bool(e.strengths),
        eligibility=e.eligibility_status,
    )


def _strong_entries(entries) -> list:
    return [e for e in entries if _is_strong_entry(e)]

_DIMENSION_LABEL = {
    "degree_level": "degree level", "field": "field of study",
    "career_direction": "career direction", "citizenship_eligibility": "eligibility",
    "funding": "funding coverage", "deadline": "application timing",
    "research": "research experience", "professional_experience": "experience",
    "leadership_impact": "leadership and impact",
    "graduation_timing": "graduation timing",
    "academic_requirements": "academic background",
    "language_requirements": "language requirements",
}


def _dim(row_label: str) -> str:
    return _DIMENSION_LABEL.get(row_label, row_label)


class ActionPlanGenerator:
    def generate(self, profile: ProfileAnalysis, report: OpportunityReport
                 ) -> StrategicActionPlan:
        entries = report.entries
        strong_entries = _strong_entries(entries)
        immediate: list[PlanAction] = []
        gaps: list[GapAction] = []
        reminders: list[VerificationReminder] = []
        thirty_day: list[PlanAction] = []
        three_six: list[PlanAction] = []

        # --- from each report entry: evidence-state-driven actions -----------
        # Weak/moderate entries stay in the report for visibility and still get
        # verification/remediation actions, but only strong targets get
        # deadline-driven application (or future-cycle preparation) steps (DQ5).
        for e in entries:
            cid = e.candidate_id or ""
            label = e.name
            if _is_strong_entry(e):
                if e.deadline.status == "stale":
                    immediate.append(PlanAction(
                        action=f"Monitor the official page of '{label}' for the next "
                               f"application cycle announcement",
                        rationale=f"the verified deadline ({e.deadline.value}) belongs "
                                  "to a past cycle; no future date was inferred",
                        priority=ActionPriority.HIGH if e.compatibility_score >= 60
                        else ActionPriority.MEDIUM,
                        related_opportunity_ids=[cid], related_dimension="deadline",
                        expected_outcome="known current cycle date", effort="low"))
                    reminders.append(VerificationReminder(
                        issue=f"'{label}' deadline is stale (past cycle)",
                        action="watch the official program page for the next cycle "
                               "before treating it as an application target",
                        related_opportunity_ids=[cid]))
                elif e.deadline.status == "current":
                    immediate.append(PlanAction(
                        action=f"Begin application preparation for '{label}' — verified "
                               f"deadline {e.deadline.value}",
                        rationale="the verified deadline is ahead; this is an "
                                  "actionable opportunity",
                        priority=ActionPriority.CRITICAL, related_opportunity_ids=[cid],
                        related_dimension="deadline",
                        expected_outcome="application submitted before the deadline",
                        effort="high"))
                elif e.deadline.status == "conflicting":
                    reminders.append(VerificationReminder(
                        issue=f"'{label}' has conflicting deadline information",
                        action="resolve the deadline conflict on the official source "
                               "before planning around any date",
                        related_opportunity_ids=[cid]))
            # unknowns -> verification actions (never deficiencies)
            for u in e.unknowns[:4]:
                dim = u.split(":")[0].strip()
                reminders.append(VerificationReminder(
                    issue=f"{_dim(dim)} for '{label}' could not be verified",
                    action=f"verify {_dim(dim)} from the official source "
                           f"({e.source_url}) before treating this opportunity "
                           "as an application target",
                    related_opportunity_ids=[cid]))
                gaps.append(GapAction(
                    gap=f"{_dim(dim)} unverified for '{e.name}'",
                    evidence=u.split(":", 1)[-1].strip()[:160] if ":" in u else u[:160],
                    impact="unresolved requirement — verify before treating as an "
                           "application target (not a deficiency)",
                    action=f"Verify {_dim(dim)} from the official source",
                    timeframe="30 days", kind="unknown"))
            for r in e.risks[:3]:
                if "deadline" in r.lower():
                    continue
                dim = r.split(":")[0].strip()
                gaps.append(GapAction(
                    gap=f"{_dim(dim)} appears contradicted for '{label}'",
                    evidence=r.split(":", 1)[-1].strip()[:160],
                    impact="may block eligibility if confirmed",
                    action=f"confirm the official {_dim(dim)} rules; if the "
                           "contradiction stands, deprioritize this opportunity",
                    timeframe="30 days", related_opportunities=[cid or None][:1] if cid else [],
                    kind="contradicted"))
        # dedupe reminders by (issue)
        seen = set()
        reminders = [r for r in reminders
                     if (r.issue not in seen, seen.add(r.issue))[0]]

        # --- from 2A profile gaps ---------------------------------------------
        for g in profile.profile_gaps[:5]:
            area = g.area
            remediation = self._gap_remediation(area)
            if remediation is None:
                # unmapped gap area: conservative omission (a generic action
                # could look like invented advice); the gap still surfaces in
                # overview.preparation_priorities
                continue
            gaps.append(GapAction(
                gap=area, evidence=g.why_it_matters,
                impact=f"affects competitiveness (severity: {g.severity})",
                action=remediation,
                timeframe="3-6 months" if g.severity != "high" else "30 days",
                kind="known_gap"))
        # --- from 2A uncertainties --------------------------------------------
        for u in profile.profile_uncertainties[:3]:
            gaps.append(GapAction(
                gap=u.point, evidence="profile analysis could not establish this",
                impact="unresolved personal-information question",
                action=u.how_to_resolve or "resolve this with the relevant office "
                                           "or document",
                timeframe="30 days", kind="unknown"))

        # --- 30-day plan -------------------------------------------------------
        thirty_day.append(PlanAction(
            action="Collect official transcript and confirm expected graduation "
                   "date in writing",
            rationale="transcripts and verified graduation timing underpin nearly "
                      "every application in the report",
            priority=ActionPriority.HIGH, expected_outcome="transcript in hand; "
                      "graduation date confirmed", effort="low"))
        thirty_day.append(PlanAction(
            action="Update CV to evidence-first format: each entry states the "
                   "demonstrated capability and result",
            rationale="reusable across all listed opportunities; recommended "
                      "preparation, not a verified requirement",
            priority=ActionPriority.HIGH, expected_outcome="one reusable CV draft",
            effort="medium"))
        documented = next((ev.value for ev in profile.user_evidence
                           if ev.kind == "award" or "hackathon" in ev.value.lower()
                           or "project" in ev.value.lower()), None)
        if documented:
            thirty_day.append(PlanAction(
                action=f"Document your strongest project evidence "
                       f"(\"{documented[:80]}\") with results and your specific role",
                rationale="your profile's most concrete evidence; directly reusable "
                          "in applications and portfolios",
                priority=ActionPriority.HIGH, expected_outcome="one documented "
                          "project write-up", effort="medium"))
        thirty_day.append(PlanAction(
            action="Draft a reusable personal-statement foundation describing your "
                   "background, direction and goals (not opportunity-specific)",
            rationale="reduces per-application effort later; recommended "
                      "preparation",
            priority=ActionPriority.MEDIUM, expected_outcome="statement skeleton "
                      "with 2-3 evidence paragraphs", effort="medium"))

        # --- 3-6 month plan (from gaps + direction) ---------------------------
        for gap in profile.profile_gaps[:4]:
            act = self._gap_remediation(gap.area)
            if act:
                three_six.append(PlanAction(
                    action=act, rationale=f"addresses profile gap '{gap.area}' "
                                          f"({gap.why_it_matters[:100]})",
                    priority=ActionPriority.HIGH if gap.severity == "high"
                    else ActionPriority.MEDIUM,
                    related_dimension=gap.area,
                    expected_outcome=f"evidence addressing '{gap.area}'",
                    effort="high"))
        if any("recommend" in str(x).lower() or "letter" in str(x).lower()
               for x in [g.area for g in profile.profile_gaps]):
            three_six.append(PlanAction(
                action="Prepare recommendation relationships: brief 2-3 potential "
                       "referees on your goals and provide your materials",
                rationale="identified gap around references",
                priority=ActionPriority.MEDIUM,
                expected_outcome="2-3 referees ready to write", effort="low"))

        # --- application preparation (advice vs verified requirements) --------
        prep = [
            PrepItem(item="CV", status="recommended_preparation",
                     reason="reusable across all listed opportunities", official_requirement=False),
            PrepItem(item="Official transcript", status="recommended_preparation",
                     reason="standard application evidence", official_requirement=False),
            PrepItem(item="Personal statement foundation", status="recommended_preparation",
                     reason="reusable narrative base", official_requirement=False),
            PrepItem(item="Project portfolio / documented projects",
                     status="recommended_preparation",
                     reason="supports technical dimensions of your matches",
                     official_requirement=False),
        ]
        # mark verified requirements only where the report says so, and only
        # for strong targets (no application prep for weak/moderate entries)
        for e in strong_entries:
            for strat in e.strategy.verify:
                if "language" in strat.lower():
                    prep.append(PrepItem(
                        item=f"English-language evidence (for '{e.name}')",
                        status="recommended_preparation",
                        reason="language requirement is currently UNVERIFIED — "
                               "confirm the official rule before investing in tests",
                        official_requirement=False))

        # --- skills / portfolio / networking / positioning ---------------------
        skills = self._skills(profile)
        portfolio = self._portfolio(profile)
        networking = self._networking(strong_entries)
        positioning = self._positioning(profile, strong_entries)

        overview = PlanOverview(
            direction=profile.career_direction.target_direction
            or profile.narrative_summary[:200] or "target direction not established",
            primary_objective=(f"Prepare competitive applications for the "
                               f"{len(strong_entries)} strong opportunit"
                               f"{'y' if len(strong_entries) == 1 else 'ies'} in this session"),
            preparation_priorities=[f"{g.area} ({g.severity})"
                                    for g in profile.profile_gaps[:3]] or
                                   ["reusable application materials"],
            n_priority_opportunities=len(strong_entries))

        plan = StrategicActionPlan(
            overview=overview,
            immediate_priorities=self._prioritize(immediate)[:6],
            thirty_day=thirty_day,
            three_to_six_month=three_six[:6],
            application_preparation=prep,
            gap_actions=gaps[:10],
            skill_development=skills,
            portfolio=portfolio,
            networking=networking,
            positioning=positioning,
            success_metrics=self._metrics(strong_entries, thirty_day, three_six),
            opportunity_next_steps=[self._next_steps(e) for e in strong_entries],
            verification_reminders=reminders[:8],
            generated_at=utcnow())
        return plan

    # --- deterministic helpers ------------------------------------------------

    @staticmethod
    def _gap_remediation(area: str) -> str | None:
        a = area.lower()
        if "research" in a or "publication" in a:
            return ("Join or initiate one research-style project and produce a "
                    "technically documented write-up (method, results, limitations)")
        if "test" in a or "gre" in a or "toefl" in a or "language" in a:
            return ("Verify the exact official test requirements first, then "
                    "schedule preparation only where confirmed necessary")
        if "recommend" in a or "letter" in a or "reference" in a:
            return ("Brief 2-3 potential referees with your CV, transcript and goals")
        if "coursework" in a or "academic" in a:
            return ("Take or self-study one advanced course in your target field "
                    "and keep verifiable evidence of completion")
        if "portfolio" in a or "project" in a:
            return ("Complete one small, well-documented project that demonstrates "
                    "end-to-end capability in your target field")
        if "leadership" in a:
            return ("Take on one role with measurable responsibility and record "
                    "its concrete outcomes")
        return None

    @staticmethod
    def _prioritize(actions: list[PlanAction]) -> list[PlanAction]:
        order = {ActionPriority.CRITICAL: 0, ActionPriority.HIGH: 1,
                 ActionPriority.MEDIUM: 2, ActionPriority.LOW: 3}
        return sorted(actions, key=lambda a: (order[a.priority], a.action))

    def _skills(self, profile: ProfileAnalysis) -> list[SkillAction]:
        out = []
        for g in profile.profile_gaps[:4]:
            act = self._gap_remediation(g.area)
            if act and ("course" in act or "project" in act or "research" in act):
                out.append(SkillAction(
                    skill=g.area, connected_to=f"profile gap: {g.why_it_matters[:100]}",
                    action=act))
        return out[:3]

    def _portfolio(self, profile: ProfileAnalysis) -> list[PortfolioAction]:
        out = []
        has_projects = any(ev.kind in ("award", "other")
                           and ("project" in ev.value.lower()
                                or "hackathon" in ev.value.lower())
                           for ev in profile.user_evidence)
        if has_projects:
            out.append(PortfolioAction(
                objective="Turn your existing project into portfolio-grade evidence",
                demonstrates="end-to-end delivery: problem, approach, results",
                artifact="documented repository or write-up with README, results "
                         "and your role", related_gap=None))
        if any("research" in g.area.lower() or "publication" in g.area.lower()
               for g in profile.profile_gaps):
            out.append(PortfolioAction(
                objective="Produce one research-style write-up",
                demonstrates="research methods and structured reasoning",
                artifact="short technical report (method, evaluation, limitations)",
                related_gap=next(g.area for g in profile.profile_gaps
                                 if "research" in g.area.lower()
                                 or "publication" in g.area.lower())))
        return out[:3]

    @staticmethod
    def _networking(entries) -> list[NetworkingAction]:
        out = []
        top = entries[0] if entries else None
        if top:
            out.append(NetworkingAction(
                action=f"Identify 3 alumni or current students of '{top.name}' and "
                       "study their backgrounds (names not known to Beyond — you "
                       "must find them on the official site or LinkedIn)",
                rationale="realistic expectations and referral insight for your "
                          "top-ranked opportunity"))
            if top.organization:
                out.append(NetworkingAction(
                    action=f"Identify 2-3 people working at {top.organization} in "
                           "your target field and follow their work",
                    rationale="informed contact is more useful than cold outreach"))
        out.append(NetworkingAction(
            action="Reconnect with mentors or supervisors who know your work well "
                   "enough to write about it specifically",
            rationale="groundwork for recommendation letters"))
        return out[:3]

    @staticmethod
    def _positioning(profile: ProfileAnalysis, entries) -> str:
        parts = []
        if profile.profile_snapshot:
            parts.append(profile.profile_snapshot.split(".")[0])
        cd = profile.career_direction
        if cd and cd.target_direction:
            parts.append(f"targeting {cd.target_direction.strip('.').lower()}")
        if entries:
            top = entries[0]
            supported = [s.split(":")[0] for s in top.strengths[:3]]
            if supported:
                parts.append("with demonstrated alignment in " + ", ".join(supported))
        if not parts:
            return "Positioning could not be established from the available profile."
        return ("Position on concrete evidence: " + "; ".join(parts) +
                ". Keep claims tied to documented work.")

    @staticmethod
    def _metrics(entries, thirty_day, three_six) -> list[SuccessMetric]:
        n_verify = sum(len(e.unknowns) for e in entries)
        actionable = [e for e in entries if e.deadline.status == "current"]
        return [
            SuccessMetric(horizon="30 days",
                          metric=f"{min(n_verify, 5)} verification questions from the "
                                 "report resolved from official sources"),
            SuccessMetric(horizon="30 days",
                          metric=f"{len(thirty_day)} 30-day actions completed "
                                 "(CV, transcript, project documentation)"),
            SuccessMetric(horizon="3 months",
                          metric="2 portfolio artifacts documented to evidence-grade"),
            SuccessMetric(horizon="6 months",
                          metric=f"{len(actionable)} applications submitted to "
                                 "verified-deadline opportunities" if actionable
                                 else "application materials ready before the next "
                                      "cycles open"),
        ]

    @staticmethod
    def _next_steps(e) -> OpportunityNextSteps:
        if e.deadline.status == "stale":
            status = (f"past-cycle deadline ({e.deadline.value}); compatibility "
                      f"{e.compatibility_score}/100 — future-cycle preparation target")
            steps = [
                "Monitor the official program page for the next cycle announcement",
                "Verify eligibility scope from the official source",
                "Prepare reusable materials (CV, statement, project evidence)",
                "Draft opportunity-specific materials once the cycle opens",
                "Review the official application instructions when published",
            ]
        elif e.deadline.status == "current":
            status = (f"verified deadline {e.deadline.value}; compatibility "
                      f"{e.compatibility_score}/100 — actionable")
            steps = [
                f"Prepare for the verified deadline ({e.deadline.value})",
                "Verify any unknown dimensions listed in the report first",
                "Prepare relevant project evidence",
                "Draft tailored application materials",
                "Review official application instructions",
            ]
        else:
            status = (f"deadline {e.deadline.status}; compatibility "
                      f"{e.compatibility_score}/100")
            steps = [
                "Verify the current application cycle from the official source",
                "Verify eligibility scope",
                "Prepare reusable materials in parallel",
            ]
        return OpportunityNextSteps(candidate_id=e.candidate_id, name=e.name,
                                    rank=e.rank, status_line=status, steps=steps)
