"""ONE controlled live end-to-end backend validation: 2A→2B→2C→2D→2E→2F→2G
through the real API surface. Bounded: 2 discovery queries, 2 verifications,
2 advisor questions. No intentional quota triggering."""
import json, sys
sys.path.insert(0, "."); sys.path.insert(0, "..")
from fastapi.testclient import TestClient
import backend.app.main as m
from app.config import load_settings
s = load_settings(); s.validate()

with TestClient(m.app) as c:
    rec = {}
    # 2A
    r = c.post("/api/profile", json={"session_id": None, "profile": {
        "current_degree_program": "BSc Computer Science, final year",
        "university_institution": "University of Nairobi", "country": "Kenya",
        "expected_graduation_date": "July/August 2027", "field_of_study": "Computer Science",
        "technical_skills": ["Python", "TensorFlow"],
        "work_internship_experience": "6-month fintech internship; TA for Data Structures",
        "achievements_awards": ["National hackathon winner"],
        "career_goals": ["Fully funded Master's in ML/AI abroad"],
        "target_degree": "Master's", "target_fields_specializations": ["ML/AI"],
        "funding_requirements": "Fully funded (tuition + living)"}})
    assert r.status_code == 200, r.text[:300]
    sid = r.json()["session_id"]
    rec["2A"] = {"provider": r.json()["analysis"]["provider"],
                 "signals": bool(r.json()["analysis"]["search_signals"].get("target_field"))}
    # 2B (bounded: 2 queries; one honest retry if both providers had a bad minute)
    r = c.post("/api/discover", json={"session_id": sid, "max_queries": 2})
    d = r.json(); assert r.status_code == 200, str(d)[:300]
    if not d["candidates"]:
        print("2B first attempt:", d["status"], "|", d.get("degraded_reason", "")[:120],
              "- retrying once after 65s pause")
        import time as _t; _t.sleep(65)
        r = c.post("/api/discover", json={"session_id": sid, "max_queries": 2})
        d = r.json(); assert r.status_code == 200, str(d)[:300]
    rec["2B"] = {"status": d["status"], "fallback_used": d["fallback_used"],
                 "candidates": len(d["candidates"]),
                 "query_statuses": [q["status"] for q in d["query_runs"]]}
    # 2C
    r = c.post("/api/verify", json={"session_id": sid, "limit": 2})
    assert r.status_code == 200, str(r.json())[:300]
    v = r.json()["verified"]
    rec["2C"] = {"verified_runs": r.json()["n_verified_runs"],
                 "overall": [x["overall_status"] for x in v],
                 "conflicts": [x["conflicts"] for x in v],
                 "stale": [x["stale_claims"] for x in v]}
    # 2D
    r = c.post("/api/match", json={"session_id": sid})
    assert r.status_code == 200, str(r.json())[:300]
    rec["2D"] = {"ranking": [(x["rank"], x["opportunity"][:35], x["compatibility_score"],
                              x["confidence_score"], x["eligibility_status"],
                              x["actionability_status"]) for x in r.json()["ranking"]]}
    # 2E
    r = c.post("/api/report", json={"session_id": sid})
    assert r.status_code == 200, str(r.json())[:300]
    rep = r.json()
    rec["2E"] = {"entries": rep["overview"]["n_opportunities"],
                 "deadline_states": [e["deadline"]["status"] for e in rep["entries"]],
                 "funding_states": [e["funding"]["status"] for e in rep["entries"]]}
    # 2F
    r = c.post("/api/action-plan", json={"session_id": sid})
    assert r.status_code == 200, str(r.json())[:300]
    plan = r.json()
    rec["2F"] = {"immediate": [a["action"][:50] for a in plan["immediate_priorities"][:2]],
                 "metrics": len(plan["success_metrics"])}
    # 2G
    q1 = "Which opportunity should I prioritize and why?"
    r1 = c.post("/api/advisor/chat", json={"session_id": sid, "message": q1})
    assert r1.status_code == 200, str(r1.json())[:300]
    a1 = r1.json()
    r2 = c.post("/api/advisor/chat", json={"session_id": sid,
                "message": "What should I verify before applying to your top pick?"})
    assert r2.status_code == 200
    a2 = r2.json()
    rec["2G"] = {"answers": [a1["answer"][:120], a2["answer"][:120]],
                 "referenced_ids": [a1["referenced_opportunity_ids"],
                                    a2["referenced_opportunity_ids"]],
                 "provider": a1["provider"]}
    print(json.dumps(rec, indent=2, ensure_ascii=False))
