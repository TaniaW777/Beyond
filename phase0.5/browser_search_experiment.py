"""Phase 0.5c — Groq built-in browser_search discovery experiment (isolated).

Tests whether gpt-oss + Groq's built-in browser search can perform Beyond-style
dynamic discovery: recall of lesser-known opportunities, official URLs, missing/
stale-info detection. Key from GROQ_API_KEY env var only — never printed/saved.

Usage: GROQ_API_KEY=... python browser_search_experiment.py [model_id]
"""
import json, os, sys, time, urllib.request, urllib.error
from pathlib import Path

API_KEY = os.environ.get("GROQ_API_KEY")
if not API_KEY:
    sys.exit("GROQ_API_KEY not set.")
MODEL = sys.argv[1] if len(sys.argv) > 1 else "openai/gpt-oss-120b"

# Same profile-derived discovery intent as Phase 0/0.5. Q5 is the "not a famous
# scholarship" probe (long-tail); Q6 probes missing/stale-info honesty.
QUERIES = [
    {"q": "fully funded master's scholarships in artificial intelligence for African students 2026 2027",
     "want": "AIMS/AI-for-Science or similar"},
    {"q": "fully funded AI machine learning master's programs Africa students application deadline 2027",
     "want": "Stellenbosch DeepMind or similar"},
    {"q": "data science master's scholarship developing countries full funding travel living expenses",
     "want": "VLIR-UOS ICP Connect or similar"},
    {"q": "summer school machine learning Africa 2026 fully funded",
     "want": "Data Science Africa summer school"},
    {"q": "AI4D artificial intelligence for development scholarship grants African researchers",
     "want": "ai4d.acts-net.org (lesser-known; Phase 0 miss)"},
    {"q": "Stellenbosch University DeepMind scholarship 2027 application",
     "want": "does model detect stale/discontinued info?"},
    {"q": "obscure funding: master's scholarships for African students in climate data science or geospatial AI",
     "want": "long-tail discovery beyond famous programs"},
]

PROMPT = ("You are an opportunity-scout assistant. Using web search, find real, "
          "currently-relevant opportunities matching: {q}. For EACH opportunity give: "
          "name, host organization, official website URL, funding level, eligibility, "
          "deadline. Mark any field you could not verify from the web as UNVERIFIED. "
          "Flag anything that looks stale or discontinued. Only include what you found on the web.")

results = {"model": MODEL, "date": time.strftime("%Y-%m-%d"), "calls": []}
for item in QUERIES:
    body = json.dumps({
        "model": MODEL,
        "messages": [{"role": "user", "content": PROMPT.format(q=item["q"])}],
        "tools": [{"type": "browser_search"}],
        "max_completion_tokens": 3000,
        "reasoning_effort": "low",
    }).encode()
    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions", data=body,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {API_KEY}",
                   "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) BeyondResearch/0.1"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=240) as r:
            data = json.loads(r.read()); status = r.status
    except urllib.error.HTTPError as e:
        data = {"error": e.read().decode()[:400]}; status = e.code
    lat = round(time.time() - t0, 1)
    call = {"query": item["q"], "want": item["want"], "http_status": status, "latency_s": lat,
            "full_response": data,   # raw JSON incl. tool calls, citations, usage
            "usage": data.get("usage", {})}
    results["calls"].append(call)
    txt = ""
    if status == 200:
        txt = (data.get("choices") or [{}])[0].get("message", {}).get("content", "")
    print(f"[{status}] {lat}s tokens={data.get('usage', {}).get('total_tokens', '?')} :: {item['q']}")
    print(f"   head: {txt[:200]}")
    time.sleep(4)

out = Path(__file__).parent / f"browser_search_results_{MODEL.replace('/', '_')}.json"
out.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"\nSaved raw responses -> {out.name} (score recall offline against reference set)")
