"""DQ9 evidence report for one finished session (read-only, no LLM call).

Run it AFTER a real-provider journey, against the local backend that ran it,
from the repository root (Linux: backend/.venv/bin/python):

    backend/.venv/Scripts/python.exe -m backend.tools.dq9_report <session_id> > dq9_run1.md

It only issues GETs to a loopback address (default http://127.0.0.1:8000) and
prints Markdown: objectives, every query run (status, HTTP, error category,
retries, tokens), selection and wrong-type exclusions, report labels, plan
steps and advisor turns, plus the DQ9 checks (H1, H2, U2–U4, Q4, DQ5 plan
rule). It never prints the session ID, and it does not contact Groq.
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.parse
import urllib.request

LOOPBACK = {"127.0.0.1", "localhost", "::1"}


def fetch(api: str, session_id: str) -> dict:
    host = urllib.parse.urlparse(api).hostname
    if host not in LOOPBACK:
        raise SystemExit(f"refusing non-loopback API host {host!r}: this tool only reads a local backend")
    base = api.rstrip("/") + "/api/session/" + urllib.parse.quote(session_id, safe="")

    def get(path: str):
        try:
            with urllib.request.urlopen(base + path, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 404 and path:
                return None
            raise

    return {"summary": get(""), "analysis": get("/analysis"), "report": get("/report"),
            "plan": get("/action-plan"), "history": get("/advisor/history")}


_STRONG_FUTURE_CYCLE_LABELS = frozenset({
    "future-cycle preparation target",
    "future-cycle preparation target (verify eligibility)",
})


def is_strong_priority_label(label: object) -> bool:
    """Return True when a report priority_label denotes a DQ5 strong target."""
    norm = str(label or "").strip().lower()
    if not norm:
        return False
    return (
        norm.startswith(("high-priority", "high ", "strong fit"))
        or norm in _STRONG_FUTURE_CYCLE_LABELS
    )


def _step_display_name(step: object) -> str:
    if isinstance(step, dict):
        name = step.get("name")
        if isinstance(name, str) and name.strip():
            return name
    return "<missing>"


def _check_dq5(entries: list, plan: object) -> tuple[bool | None, str]:
    strong_entries = [
        e for e in entries
        if isinstance(e, dict)
        and isinstance(e.get("name"), str)
        and e.get("name").strip()
        and is_strong_priority_label(e.get("priority_label"))
    ]
    strong_names = {e["name"] for e in strong_entries}
    strong_ids_by_name: dict[str, set[str]] = {}
    for e in strong_entries:
        cid = e.get("candidate_id")
        if cid is not None and cid != "":
            strong_ids_by_name.setdefault(e["name"], set()).add(cid)

    if not plan:
        return None, f"strong {sorted(strong_names)}; with steps []"

    raw_steps = plan.get("opportunity_next_steps") if isinstance(plan, dict) else None
    steps = raw_steps if isinstance(raw_steps, list) else ([] if raw_steps is None else [raw_steps])

    def _valid_step(step: object) -> bool:
        if not isinstance(step, dict):
            return False
        name = step.get("name")
        if not isinstance(name, str) or not name.strip() or name not in strong_names:
            return False
        step_cid = step.get("candidate_id")
        populated_cids = strong_ids_by_name.get(name)
        if step_cid is not None and populated_cids:
            return step_cid in populated_cids
        return True

    passed = bool(isinstance(plan, dict) and all(_valid_step(s) for s in steps))
    stepped_names = {_step_display_name(s) for s in steps}
    return passed, f"strong {sorted(strong_names)}; with steps {sorted(stepped_names)}"


def _row(*cells) -> str:
    return "| " + " | ".join("" if c is None else str(c).replace("|", "/") for c in cells) + " |"


def checks(data: dict) -> list[tuple[str, bool | None, str]]:
    """(name, passed or None when not applicable, evidence)"""
    disc = (data.get("summary") or {}).get("discovery") or {}
    runs = disc.get("query_runs") or []
    entries = (data.get("report") or {}).get("entries") or []
    plan = data.get("plan") or {}
    stats = disc.get("selection_statistics") or {}
    out: list[tuple[str, bool | None, str]] = []

    rate_limited = [r["query_index"] for r in runs if r.get("http_status") == 429 or r.get("error_category") == "rate_limited"]
    out.append(("H1: no Groq 429 stopped the run early", not rate_limited,
                f"429 on queries {rate_limited}" if rate_limited else f"{len(runs)} query runs, none rate-limited"))
    selected = disc.get("selected_ids") or []
    out.append(("H2: candidates with URLs were selected", bool(selected),
                f"selected {len(selected)}, unchecked_without_url {disc.get('unchecked_without_url')}"))
    now = [o for o in disc.get("objectives") or [] if o.get("horizon") == "now"]
    unsearched = [o["id"] for o in now if not o.get("attempted_query_indices")]
    out.append(("Every current objective was searched (cap 4 queries)", not unsearched if now else None,
                f"unsearched: {unsearched}" if unsearched else f"{len(now)} current objectives"))
    with_candidates = sum(1 for r in runs if (r.get("candidates") or 0) > 0)
    out.append(("U2: queries returned parseable candidates", with_candidates > 0 if runs else None,
                f"{with_candidates}/{len(runs)} queries returned candidates"))
    tokens = [r.get("tokens_spent") for r in runs if r.get("tokens_spent")]
    out.append(("U4: tokens per query recorded", bool(tokens) if runs else None,
                f"per query: {tokens}, total {disc.get('tokens_spent')}"))
    excluded = set(stats.get("excluded_wrong_type_ids") or [])
    leaked = [
        e.get("name") or "<missing>"
        for e in entries
        if isinstance(e, dict) and e.get("candidate_id") in excluded
    ]
    out.append(("Q4: no wrong-type result in the report", not leaked,
                f"excluded {sorted(excluded)}; in report: {leaked}"))
    dq5_ok, dq5_ev = _check_dq5(entries, plan)
    out.append(("DQ5: application steps only for strong targets", dq5_ok, dq5_ev))
    return out


def render(data: dict) -> str:
    s = data.get("summary") or {}
    disc = s.get("discovery") or {}
    a = data.get("analysis") or {}
    lines = ["# DQ9 run evidence", "",
             f"Generation {s.get('generation')} · discovery status `{disc.get('status')}` · complete `{disc.get('complete')}`"
             f" · provider `{disc.get('provider')}` · fallback used `{disc.get('fallback_used')}`", "", "## Checks", "",
             _row("Check", "Result", "Evidence"), _row("---", "---", "---")]
    for name, ok, ev in checks(data):
        lines.append(_row(name, "n/a" if ok is None else ("PASS" if ok else "FAIL"), ev))
    lines += ["", "## Objectives (U3: compare with what the student wrote)", "", _row("id", "type", "horizon", "quote"), _row("---", "---", "---", "---")]
    for o in (a.get("search_signals") or {}).get("objectives") or []:
        lines.append(_row(o.get("id"), o.get("type"), o.get("horizon"), o.get("quote")))
    lines += ["", "## Query runs", "", _row("#", "objective", "theme", "status", "HTTP", "error", "attempts", "retry after", "candidates", "tokens", "ms"),
              _row(*["---"] * 11)]
    for r in disc.get("query_runs") or []:
        lines.append(_row(r.get("query_index"), r.get("objective_id"), r.get("theme"), r.get("status"), r.get("http_status"),
                          r.get("error_category"), r.get("attempts"), r.get("retry_after_s"), r.get("candidates"),
                          r.get("tokens_spent"), r.get("duration_ms")))
    st = disc.get("selection_statistics") or {}
    lines += ["", f"Selection: {st.get('selected_count')} selected, {st.get('excluded_wrong_type')} excluded as wrong type, "
              f"{st.get('unchecked_without_url')} without URL.", "", "## Report entries", "",
              _row("rank", "name", "objectives", "label", "fit", "confidence", "timing", "origin"), _row(*["---"] * 8)]
    for e in (data.get("report") or {}).get("entries") or []:
        lines.append(_row(e.get("rank"), e.get("name"), ",".join(e.get("objective_ids") or []), e.get("priority_label"),
                          e.get("compatibility_score"), e.get("confidence_score"), e.get("actionability_status"), e.get("origin")))
    lines += ["", "## Advisor turns (DQ7 wording review)", ""]
    msgs = (data.get("history") or {}).get("messages") or []
    if not msgs:
        lines.append("No advisor messages in this session.")
    for m in msgs:
        lines.append(f"- **{m.get('role')}**: {str(m.get('content', '')).strip()}")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("session_id")
    p.add_argument("--api", default="http://127.0.0.1:8000")
    args = p.parse_args(argv)
    sys.stdout.write(render(fetch(args.api, args.session_id)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
