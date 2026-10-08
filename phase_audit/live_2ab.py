import sys, json
sys.path.insert(0, "."); sys.path.insert(0, "..")
from fastapi.testclient import TestClient
import backend.app.main as m
with TestClient(m.app) as c:
    r = c.post("/api/profile", json={"session_id": None, "profile": {
        "current_degree_program": "BSc Computer Science, final year",
        "country": "Kenya", "field_of_study": "Computer Science",
        "target_degree": "Master's", "target_fields_specializations": ["ML/AI"],
        "career_goals": ["Fully funded Master's in ML/AI abroad"],
        "funding_requirements": "Fully funded"}})
    sid = r.json()["session_id"]
    d = c.post("/api/discover", json={"session_id": sid, "max_queries": 1}).json()
    print(json.dumps({"provider_2A": r.json()["analysis"]["provider"],
                      "status_2B": d["status"], "fallback_used": d["fallback_used"],
                      "candidates": len(d["candidates"]),
                      "query_statuses": [q["status"] for q in d["query_runs"]]}, indent=1))
