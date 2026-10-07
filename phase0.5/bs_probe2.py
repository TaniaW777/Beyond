import json, os, time, urllib.request, urllib.error
from pathlib import Path
API_KEY = os.environ["GROQ_API_KEY"]
MODEL = os.environ.get("MODEL", "openai/gpt-oss-120b")
QS = [
 "data science master's scholarship developing countries full funding travel living expenses",  # VLIR-UOS probe
 "fully funded AI machine learning master's programs Africa students application deadline 2027",  # blocked ref query
 "fully funded fellowships or grants 2027 for journalists or lawyers from developing countries",  # long-tail, non-AI
]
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
    print(f"[{st}] {q}\n{txt[:500]}\ntokens: {d.get('usage',{}).get('total_tokens')}\n---")
    time.sleep(120)
Path(f"bs_probe2_{MODEL.replace('/','_')}.json").write_text(json.dumps(res,indent=2,ensure_ascii=False),encoding="utf-8")
