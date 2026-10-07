import json, os, time, urllib.request, urllib.error
from pathlib import Path
API_KEY = os.environ["GROQ_API_KEY"]
MODEL = os.environ.get("MODEL", "openai/gpt-oss-20b")
QS = ["AI4D artificial intelligence for development scholarship grants African researchers",
      "obscure funding: master's scholarships for African students in climate data science or geospatial AI"]
PROMPT = ("You are an opportunity-scout assistant. Using web search, find real, "
          "currently-relevant opportunities matching: {q}. For EACH opportunity give: "
          "name, host organization, official website URL, funding level, eligibility, "
          "deadline. Mark any field you could not verify from the web as UNVERIFIED. "
          "Flag anything that looks stale or discontinued. Only include what you found on the web.")
res = {"model": MODEL, "calls": []}
for q in QS:
    body = json.dumps({"model": MODEL, "messages": [{"role":"user","content":PROMPT.format(q=q)}],
        "tools": [{"type": "browser_search"}], "max_completion_tokens": 3000,
        "reasoning_effort": "low"}).encode()
    req = urllib.request.Request("https://api.groq.com/openai/v1/chat/completions", data=body,
        headers={"Content-Type":"application/json","Authorization":f"Bearer {API_KEY}",
                 "User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) BeyondResearch/0.1"})
    t0=time.time()
    try:
        with urllib.request.urlopen(req, timeout=240) as r:
            d=json.loads(r.read()); st=r.status
    except urllib.error.HTTPError as e:
        d={"error":e.read().decode()[:300]}; st=e.code
    txt = (d.get("choices") or [{}])[0].get("message",{}).get("content","") if st==200 else ""
    res["calls"].append({"query":q,"status":st,"latency_s":round(time.time()-t0,1),
                         "usage":d.get("usage",{}),"content":txt})
    print(f"[{st}] {q}"); print(txt[:600]); print("tokens:", d.get("usage",{}).get("total_tokens"))
    time.sleep(90)
Path(f"bs_probe_{MODEL.replace('/','_')}.json").write_text(json.dumps(res,indent=2,ensure_ascii=False),encoding="utf-8")
