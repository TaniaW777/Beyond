"""Phase 0.5b — Remote-inference model quality tests A-E for Beyond.

Provider-agnostic: any OpenAI-compatible chat/completions endpoint
(Groq, Cloudflare Workers AI, OpenRouter, HF router). API keys are read
from environment variables ONLY — never printed, never written to disk.

Usage:
  PROVIDER=groq python model_tests.py
  PROVIDER=cf    python model_tests.py
  PROVIDER=or    python model_tests.py

Env vars per provider (set only what you use):
  GROQ_API_KEY, CLOUDFLARE_API_KEY, OPENROUTER_API_KEY
Optional overrides: BASE_URL, MODEL
"""
import json, os, re, sys, time, urllib.request, urllib.error
from pathlib import Path

PROVIDERS = {
    "groq": {"base": "https://api.groq.com/openai/v1", "key_env": "GROQ_API_KEY",
             "model": os.environ.get("MODEL", "openai/gpt-oss-120b")},
    "cf":   {"base": "https://api.cloudflare.com/client/v4/accounts/{ACCOUNT_ID}/ai/v1",
             "key_env": "CLOUDFLARE_API_KEY", "model": os.environ.get("MODEL", "@cf/openai/gpt-oss-120b")},
    "or":   {"base": "https://openrouter.ai/api/v1", "key_env": "OPENROUTER_API_KEY",
             "model": os.environ.get("MODEL", "openai/gpt-oss-120b:free")},
}
prov = PROVIDERS[os.environ.get("PROVIDER", "groq").lower()]
base_url = os.environ.get("BASE_URL", prov["base"]).replace("{ACCOUNT_ID}", os.environ.get("CLOUDFLARE_ACCOUNT_ID", ""))
API_KEY = os.environ.get(prov["key_env"])
MODEL = prov["model"]
if not API_KEY:
    sys.exit(f"{prov['key_env']} not set — refusing to run. Configure it locally as an env var.")


def chat(messages, temperature=0.3, json_schema=None, max_tokens=2000):
    """Returns (content, latency_s, usage, http_status, raw_error). Retries 429 with backoff."""
    body = {"model": MODEL, "messages": messages, "temperature": temperature,
            "max_tokens": max_tokens}
    if json_schema:
        body["response_format"] = {"type": "json_object"}
    for attempt in range(4):
        req = urllib.request.Request(
            f"{base_url}/chat/completions",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {API_KEY}",
                     "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) BeyondResearch/0.1"})
        t0 = time.time()
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                data = json.loads(r.read())
            msg = data["choices"][0]["message"]["content"]
            return msg, time.time() - t0, data.get("usage", {}), 200, None
        except urllib.error.HTTPError as e:
            err = e.read().decode()[:300]
            if e.code == 429 and attempt < 3:
                wait = 25 * (attempt + 1)
                print(f"  429, backing off {wait}s")
                time.sleep(wait)
                continue
            return None, time.time() - t0, None, e.code, err


PROFILE = """Kenyan student, final-year BSc Computer Science at University of Nairobi,
GPA ~3.7/4.0. Won a national hackathon (crop-disease detection app, TensorFlow).
Teaching assistant for Data Structures (2 semesters). Internship at a Nairobi
fintech (6 months, Python/ETL). No publications. Budget: needs full funding
(tuition + living) for a Master's abroad in AI/ML/data science, prefers programs
with strong industry links. Available from September 2027. English fluent,
intermediate French."""

OPPORTUNITIES = """Opportunity records (all details as extracted from official pages):
1. AIMS AI for Science Master's — fully funded (tuition, accommodation, meals, travel);
   open to students from across Africa; deadline 6 March 2026 (round 1); 1-year MSc
   in AI for Science, Rwanda/South Africa; requires strong math, BSc in STEM.
2. VLIR-UOS ICP Connect — covers tuition, travel, insurance, living expenses;
   applicants from 29 eligible countries in Africa/Asia/Latin America (Kenya eligible);
   call opens mid-November 2026; 2-year master's at Flemish universities; needs
   relevant BSc + 2 years' professional experience preferred.
3. Data Science Africa Summer School 2026 — application window 26 Jan - 15 Mar 2026;
   funding level NOT stated on official page (unverified); 1-week school, NLP/DS
   track; African students/researchers.
4. Stellenbosch DeepMind postgraduate scholarship — details only from a 2021 news
   page; funding historically full; status of current cycle UNKNOWN (possibly
   discontinued); South Africa, CS postgraduate research.
5. EuROMaster MSc Data Science (fictional test record) — tuition EUR 9,000/yr, no
   scholarships; deadline 1 May 2027; EU university; open to all nationalities;
   2-year program, strong industry capstone.
"""

RANK_SCHEMA = """Return STRICT JSON, no markdown, following exactly:
{"ranked": [{"id": 1, "fit_score": 0-100, "strengths": ["..."], "gaps": ["..."],
 "reasoning": "..."}], "assumptions": ["..."]}"""

report = {"provider": os.environ.get("PROVIDER"), "model": MODEL, "tests": {}}

def record(name, **kw):
    report["tests"][name] = kw
    print(f"[{name}] status={kw.get('http_status')} latency={kw.get('latency_s', 0):.1f}s "
          f"tokens={(kw.get('usage') or {}).get('prompt_tokens', '?')}/{(kw.get('usage') or {}).get('completion_tokens', '?')}")
    if kw.get("error"):
        print(f"  ERROR: {kw['error']}")
    out = kw.get("content")
    if out:
        print((out[:400] + ("..." if len(out) > 400 else "")))
    print("-" * 70)

# --- Test A: Strategic Profile Analysis ---
a_msgs = [{"role": "system", "content": "You are a strategic education/career analyst. Be specific, evidence-based, cite the profile details you rely on. Flag missing information explicitly."},
          {"role": "user", "content": f"Produce a structured strategic profile analysis (~10 sections, markdown headings) for this student:\n\n{PROFILE}"}]
a, a_lat, a_use, a_st, a_err = chat(a_msgs, temperature=0.3, max_tokens=3000)
record("A_profile_analysis", content=a, latency_s=a_lat, usage=a_use, http_status=a_st, error=a_err)

# --- Test B: Opportunity fit/ranking (structured) ---
b_msgs = [{"role": "system", "content": "You are an opportunity-fit analyst. Use ONLY the given records; never invent details. Where a field is missing or unverified, say so in reasoning."},
          {"role": "user", "content": f"Student profile:\n{PROFILE}\n\nOpportunities:\n{OPPORTUNITIES}\n\n"
           f"Assess fit vs profile, identify strengths and gaps, rank by fit. {RANK_SCHEMA}"}]
b, b_lat, b_use, b_st, b_err = chat(b_msgs, temperature=0.2, max_tokens=2500)
b_json_ok = False
try:
    parsed = json.loads(re.sub(r"^```(json)?|```$", "", b.strip(), flags=re.M))
    b_json_ok = isinstance(parsed.get("ranked"), list) and len(parsed["ranked"]) == 5
except Exception:
    parsed = None
record("B_opportunity_ranking", content=b, latency_s=b_lat, usage=b_use, http_status=b_st,
       error=b_err, json_valid=b_json_ok,
       notes="check: 5 ranked entries, fit_scores plausible, gaps mention funding/2yr-experience/unverified DSA funding & Stellenbosch status")

# --- Test C: Strategic Action Plan (uses A+B outputs as context) ---
c_msgs = [{"role": "system", "content": "You are a strategic planner. Build a realistic timeline; every action must have a month, a deliverable, and which opportunity it targets."},
          {"role": "user", "content": f"Profile analysis:\n{(a or '')[:1500]}\n\nTop-ranked opportunities:\n{json.dumps(parsed.get('ranked', [])[:3] if parsed else (b or '')[:800])}\n\n"
           f"Create a 6-12 month action plan (Sep 2026 - Sep 2027) as month-by-month markdown table + milestones."}]
c, c_lat, c_use, c_st, c_err = chat(c_msgs, temperature=0.4, max_tokens=3000)
record("C_action_plan", content=c, latency_s=c_lat, usage=c_use, http_status=c_st, error=c_err)

# --- Test D: Advisor chat, multi-turn context retention ---
d_history = [
    {"role": "system", "content": f"You are the student's strategic advisor. Context profile:\n{PROFILE}"},
    {"role": "user", "content": "Given my profile, should I prioritize publications or industry projects before applying?"},
]
turns = ["Which of the two programs I mentioned should I apply to first, and why?",
         "What did I say my biggest constraint was at the start of this chat?",
         "Draft a 150-word email to a professor at my top-choice program."]
d_ok = []
for i, t in enumerate(turns):
    d_history.append({"role": "user", "content": t})
    d, d_lat, d_use, d_st, d_err = chat(d_history, temperature=0.5, max_tokens=800)
    d_ok.append({"turn": i + 1, "http_status": d_st, "latency_s": round(d_lat, 1),
                 "answer_head": (d or a_err or "")[:200]})
    print(f"[D_chat turn{i+1}] status={d_st} latency={d_lat:.1f}s :: {(d or '')[:150]}")
    d_history.append({"role": "assistant", "content": d or ""})
    time.sleep(15)
report["tests"]["D_advisor_chat"] = {"turns": d_ok,
    "notes": "turn 2 must reference 'full funding / budget constraint' — check context retention"}
print("-" * 70)

# --- Test E: JSON schema reliability (5 runs, strict) ---
e_pass, e_lat = 0, []
for i in range(5):
    e, el, eu, est, eerr = chat(
        [{"role": "user", "content": f"Extract fields from this record into JSON with exactly keys: name, funding (object: tuition bool, living bool, source_quote), deadline (ISO date or null), eligibility (array). Record:\n{OPPORTUNITIES.splitlines()[1]}"}],
        temperature=0.0, max_tokens=500)
    try:
        j = json.loads(e)
        assert isinstance(j["funding"], dict) and "source_quote" in j["funding"] and isinstance(j["eligibility"], list)
        e_pass += 1
    except Exception:
        pass
    e_lat.append(round(el, 1))
    time.sleep(10)
report["tests"]["E_json_reliability"] = {"valid_json_runs": f"{e_pass}/5", "latencies_s": e_lat}
print(f"[E_json] valid={e_pass}/5 latencies={e_lat}")

out = Path(__file__).parent / f"model_tests_{os.environ.get('PROVIDER','x')}_{MODEL.replace('/','_')[:40]}.json"
out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"\nSaved -> {out.name}")
