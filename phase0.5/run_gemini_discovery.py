"""Phase 0.5 — Gemini search-grounding discovery experiment for Beyond.

Calls the Gemini API directly with the google_search tool, collects grounded
source URLs, and measures recall against the Phase 0 reference set.
The API key is read from the GEMINI_API_KEY environment variable ONLY —
it is never written to disk or included in any output artifact.

Usage:  python run_gemini_discovery.py            # discovery leg
        python run_gemini_discovery.py --fetch    # + downstream fetch/verify leg
"""
import json, os, re, sys, time, urllib.request, urllib.error
from pathlib import Path

API_KEY = os.environ.get("GEMINI_API_KEY")
if not API_KEY:
    sys.exit("GEMINI_API_KEY not set. Refusing to run.")

MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
BASE = Path(__file__).parent
CFG = json.loads((BASE / "queries.json").read_text(encoding="utf-8"))

# Discovery prompt framing: force the model to LIST opportunities so grounding
# surfaces many sources, rather than a narrative answer citing 2-3 pages.
PROMPT_TMPL = (
    "List real, currently-open opportunities matching this search need: {q}. "
    "For each: name, host organization, official website URL, funding level, "
    "eligibility, and application deadline if stated. Only include opportunities "
    "you can ground in real web sources. Do not invent anything."
)


def call_gemini(query: str):
    """One grounded generation call. Returns (text, grounding_uris, domains, latency, http_status, usage)."""
    body = json.dumps({
        "contents": [{"parts": [{"text": PROMPT_TMPL.format(q=query)}]}],
        "tools": [{"google_search": {}}],
        # temperature omitted -> server default; factual listing task
    }).encode()
    url = (f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}"
           f":generateContent?key={API_KEY}")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            data = json.loads(r.read())
            status = r.status
    except urllib.error.HTTPError as e:
        return "", [], [], time.time() - t0, e.code, e.read().decode()[:500]
    latency = time.time() - t0

    uris, domains = [], []
    # grounding metadata: candidates[].groundingMetadata.groundingChunks[].web.{uri,domain}
    for cand in data.get("candidates", []):
        gm = cand.get("groundingMetadata", {})
        for chunk in gm.get("groundingChunks", []):
            web = chunk.get("web", {})
            u, d = web.get("uri"), web.get("domain")
            if u and u not in uris:
                uris.append(u)
                domains.append(d or "")
    text = "".join(p.get("text", "") for p in
                   data.get("candidates", [{}])[0].get("content", {}).get("parts", []))
    usage = data.get("usageMetadata", {})
    return text, uris, domains, latency, status, usage


def fetch_page(url: str):
    """Fetch a page; return (status, elapsed, text_chars, final_url). Same leg as Phase 0."""
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research-verification)"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read(500_000)
            text = re.sub(r"<[^>]+>", " ", body.decode("utf-8", "ignore"))
            return r.status, round(time.time() - t0, 2), len(text), r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, round(time.time() - t0, 2), 0, url
    except Exception as e:
        return -1, round(time.time() - t0, 2), 0, f"error: {type(e).__name__}"


def main():
    only_discovery = "--fetch" not in sys.argv
    results = {"model": MODEL, "date": time.strftime("%Y-%m-%d"), "calls": [], "summary": {}}
    total_requests = 0
    for q in CFG["queries"]:
        print(f"[query] {q}", flush=True)
        text, uris, domains, latency, status, usage = call_gemini(q)
        total_requests += 1
        results["calls"].append({
            "query": q, "http_status": status, "latency_s": round(latency, 2),
            "grounded_uris": uris, "grounded_domains": domains,
            "usage": usage, "answer_text": text,
        })
        print(f"  status={status} latency={latency:.1f}s grounded_sources={len(uris)}")
        time.sleep(3)  # courtesy pacing, also lets free-tier rate limits breathe

    # ---- scoring ----
    all_uris = [u for c in results["calls"] for u in c["grounded_uris"]]
    all_domains = {d for c in results["calls"] for d in c["grounded_domains"] if d}
    recalled = {}
    for ref in CFG["reference_set"]:
        hit_domains = sorted(set(ref["domains"]) & all_domains)
        # also check whether any grounded URI contains a reference domain substring
        hit_uris = [u for u in all_uris if any(d in u for d in ref["domains"])]
        recalled[ref["org"]] = {"domains_hit": hit_domains, "uris": hit_uris[:5],
                                "recalled": bool(hit_domains or hit_uris)}
    results["summary"] = {
        "n_queries": len(CFG["queries"]),
        "n_distinct_grounded_domains": len(all_domains),
        "n_distinct_grounded_uris": len(set(all_uris)),
        "recall": f"{sum(1 for v in recalled.values() if v['recalled'])}/{len(recalled)}",
        "recalled_orgs": recalled,
        "api_search_requests_consumed": total_requests,
    }
    print("\n=== DISCOVERY SUMMARY ===")
    print(json.dumps({k: v for k, v in results["summary"].items() if k != "recalled_orgs"}, indent=2))
    print(json.dumps(recalled, indent=2))

    # ---- downstream verification leg (identical pipeline to Phase 0) ----
    if not only_discovery:
        fetches = []
        # fetch: (a) every grounded URI on a reference official domain, (b) a sample
        # of other candidate official-looking URIs to measure retrievability
        targets = []
        for ref in CFG["reference_set"]:
            targets += [u for u in set(all_uris) if any(d in u for d in ref["domains"])]
        sample = [u for u in set(all_uris) if u not in targets][:8]
        for u in targets + sample:
            st, el, chars, final = fetch_page(u)
            fetches.append({"url": u, "status": st, "elapsed_s": el,
                            "text_chars": chars, "final_url": final})
            print(f"[fetch] {st} {el}s {chars}c {u}")
            time.sleep(1)
        results["fetches"] = fetches

    out = BASE / ("gemini_results.json" if only_discovery else "gemini_results_full.json")
    out.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved -> {out.name}")


if __name__ == "__main__":
    main()
