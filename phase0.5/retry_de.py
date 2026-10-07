"""Retry Tests D (context recall) and E (JSON reliability) with 429 backoff."""
import json, os, re, time, urllib.request, urllib.error
from pathlib import Path

API_KEY = os.environ["GROQ_API_KEY"]
MODEL = os.environ.get("MODEL", "openai/gpt-oss-120b")

def chat(messages, temperature=0.3, json_mode=False, max_tokens=800, retries=4):
    body = {"model": MODEL, "messages": messages, "temperature": temperature, "max_tokens": max_tokens}
    if json_mode: body["response_format"] = {"type": "json_object"}
    for attempt in range(retries):
        req = urllib.request.Request(
            "https://api.groq.com/openai/v1/chat/completions",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {API_KEY}",
                     "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) BeyondResearch/0.1"})
        t0 = time.time()
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                d = json.loads(r.read())
            return d["choices"][0]["message"]["content"], time.time()-t0, d.get("usage"), 200, None
        except urllib.error.HTTPError as e:
            err = e.read().decode()[:200]
            if e.code == 429 and attempt < retries-1:
                wait = 20*(attempt+1); print(f"  429, backoff {wait}s"); time.sleep(wait); continue
            return None, time.time()-t0, None, e.code, err

PROFILE = """Kenyan student, final-year BSc Computer Science at University of Nairobi,
GPA ~3.7/4.0. Won a national hackathon (crop-disease detection app, TensorFlow).
Teaching assistant for Data Structures (2 semesters). Internship at a Nairobi
fintech (6 months, Python/ETL). No publications. Budget: needs full funding
(tuition + living) for a Master's abroad in AI/ML/data science. Available from
September 2027. English fluent, intermediate French."""

RECORD = """1. AIMS AI for Science Master's — fully funded (tuition, accommodation, meals, travel);
   open to students from across Africa; deadline 6 March 2026 (round 1)."""

print(f"MODEL={MODEL}")
# --- D: 3-turn context recall ---
hist = [{"role": "system", "content": f"You are the student's strategic advisor. Context profile:\n{PROFILE}"},
        {"role": "user", "content": "Given my profile, should I prioritize publications or industry projects before applying?"}]
turns = ["Which of the two options I mentioned should I apply to first, and why?",
         "What did I say my biggest constraint was at the start of this chat?",
         "Draft a 150-word email to a professor at my top-choice program."]
out = {"model": MODEL, "D": [], "E": []}
for i, t in enumerate(turns):
    hist.append({"role": "user", "content": t})
    c, lat, use, st, err = chat(hist, temperature=0.5)
    out["D"].append({"turn": i+1, "status": st, "latency_s": round(lat,1), "tokens": use,
                     "answer": c or err})
    print(f"[D{i+1}] {st} {lat:.1f}s :: {(c or err or "EMPTY")[:180]}")
    hist.append({"role": "assistant", "content": c or ""})
    time.sleep(15)

# --- E: JSON schema reliability, 5 runs, raw capture ---
for i in range(5):
    c, lat, use, st, err = chat(
        [{"role": "user", "content": "Extract fields from this record into JSON with exactly keys: name, funding (object: tuition bool, living bool, source_quote), deadline (ISO date or null), eligibility (array). Record:\n" + RECORD}],
        temperature=0.0, json_mode=True, max_tokens=500)
    ok = False; why = ""
    try:
        j = json.loads(c)
        assert isinstance(j["funding"], dict) and "source_quote" in j["funding"] and isinstance(j["eligibility"], list)
        ok = True
    except Exception as ex:
        why = f"{type(ex).__name__}: {ex}"
    out["E"].append({"run": i+1, "status": st, "latency_s": round(lat,1), "valid": ok,
                     "why": why, "raw": (c or err)})
    print(f"[E{i+1}] {st} valid={ok} :: {(c or err or "EMPTY")[:150]}")
    time.sleep(15)

# --- C retry (uses stored A/B outputs when present) ---
if os.environ.get("RETRY_C"):
    prev = {}
    for f in Path(__file__).parent.glob("model_tests_groq_*.json"):
        if MODEL.replace("/", "_") in f.name:
            prev = json.loads(f.read_text(encoding="utf-8"))["tests"]; break
    a_out = (prev.get("A_profile_analysis", {}).get("content") or "")[:1500]
    b_out = json.dumps(json.loads(re.sub(r"^```(json)?|```$", "",
        (prev.get("B_opportunity_ranking", {}).get("content") or "{}").strip(), flags=re.M))
        .get("ranked", [])[:3]) if prev else "{}"
    c_msgs = [
        {"role": "system", "content": "You are a strategic planner. Build a realistic timeline; every action must have a month, a deliverable, and which opportunity it targets."},
        {"role": "user", "content": f"Profile analysis:\n{a_out}\n\nTop-ranked opportunities:\n{b_out}\n\nCreate a 6-12 month action plan (Sep 2026 - Sep 2027) as month-by-month markdown table + milestones."}]
    c, lat, use, st, err = chat(c_msgs, temperature=0.4, max_tokens=3000)
    out["C"] = {"status": st, "latency_s": round(lat, 1), "tokens": use, "content": c or err}
    print(f"[C] {st} {lat:.1f}s :: {(c or err or "EMPTY")[:200]}")

p = Path(__file__).parent / f"retry_de_{MODEL.replace('/','_')}.json"
p.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
print("saved ->", p.name)
