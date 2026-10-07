import json, os, time, urllib.request, urllib.error
from pathlib import Path
API_KEY = os.environ["GROQ_API_KEY"]
MODEL = os.environ.get("MODEL", "openai/gpt-oss-20b")
PROMPT = ("You are an opportunity-scout assistant. Using web search, find real, "
          "currently-relevant opportunities matching: {q}. For EACH opportunity give: "
          "name, host organization, official website URL, funding level, eligibility, "
          "deadline. Mark any field you could not verify from the web as UNVERIFIED. "
          "Flag anything that looks stale or discontinued. Only include what you found on the web. "
          "Keep browsing brief.")
body = json.dumps({"model": MODEL, "messages": [{"role":"user","content":PROMPT.format(
        q="VLIR-UOS ICP Connect scholarship developing countries master's")}],
    "tools": [{"type": "browser_search"}], "max_completion_tokens": 2000,
    "reasoning_effort": "low"}).encode()
req = urllib.request.Request("https://api.groq.com/openai/v1/chat/completions", data=body,
    headers={"Content-Type":"application/json","Authorization":f"Bearer {API_KEY}",
             "User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) BeyondResearch/0.1"})
try:
    with urllib.request.urlopen(req, timeout=240) as r:
        d=json.loads(r.read()); st=r.status
except urllib.error.HTTPError as e:
    d={"error":e.read().decode()[:300]}; st=e.code
txt = (d.get("choices") or [{}])[0].get("message",{}).get("content","") if st==200 else ""
print(f"[{st}] tokens: {d.get('usage',{}).get('total_tokens')}")
print(txt[:800])
Path("bs_probe4_vlir.json").write_text(json.dumps({"status":st,"usage":d.get("usage",{}),"content":txt},indent=2,ensure_ascii=False),encoding="utf-8")
