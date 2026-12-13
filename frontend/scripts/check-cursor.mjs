// Cursor check: every clickable element (and every child under it) must show
// cursor "pointer"; disabled controls "not-allowed"; text fields keep the text cursor.
//
// Clickable = a[href], button, [role=button|link|tab], summary, label[for], [data-nav],
// or any element with a React onClick handler (read from the DOM, so controls that
// are clickable only through JS are included).
//
// Needs the app running (pnpm dev on 8443, backend on 8000 for the "data" state) and a
// Chromium binary: set CHROME to its path. No dependency; drives Chromium over CDP.
//   CHROME=/path/to/chrome node scripts/check-cursor.mjs [--base http://127.0.0.1:8443]
// Exits 1 when any check fails. Requests to non-loopback hosts are blocked.
import { spawn } from "node:child_process"
import fs from "node:fs"
import os from "node:os"
import path from "node:path"

const args = process.argv.slice(2)
const BASE = args.includes("--base") ? args[args.indexOf("--base") + 1] : "http://127.0.0.1:8443"
const CHROME = process.env.CHROME
if (!CHROME || !fs.existsSync(CHROME)) { console.error("Set CHROME to a Chromium/Chrome binary."); process.exit(2) }
const PORT = 9336
const ROUTES = ["/", "/start", "/review", "/analysis", "/profile", "/opportunities", "/opportunity", "/action-plan",
                "/mission", "/advisor", "/guide", "/edit-inputs", "/recover"]
const MODES = [
  { name: "desktop-light", width: 1280, height: 800, mobile: false, scheme: "light" },
  { name: "desktop-dark", width: 1280, height: 800, mobile: false, scheme: "dark" },
  { name: "mobile-light", width: 375, height: 812, mobile: true, scheme: "light" },
  { name: "mobile-dark", width: 375, height: 812, mobile: true, scheme: "dark" },
]
const DRAFT = { personal_story_background: "Final-year Computer Science student who tutors first-year students.",
  primary_field: "ML/AI", career_goals_text: "Applied ML research for public-interest work.",
  immediate_priority: "A fully funded Master's in ML/AI" }
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

async function post(p, body) {
  const r = await fetch(BASE + p, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) })
  if (!r.ok) throw new Error(`${p} ${r.status}`)
  return r.json()
}

/** One full journey through the API, so result screens render their controls. */
async function seed() {
  const s = await post("/api/session", {})
  const prof = await post("/api/profile", { session_id: s.session_id, profile: {
    immediate_priority: DRAFT.immediate_priority, personal_story_background: DRAFT.personal_story_background,
    target_fields_specializations: [DRAFT.primary_field], career_goals: [DRAFT.career_goals_text] } })
  const sid = prof.session_id
  const d = await post("/api/discover", { session_id: sid, generation: prof.generation })
  for (const id of d.selected_ids) await post("/api/verify", { session_id: sid, generation: d.generation, candidate_ids: [id] })
  await post("/api/match", { session_id: sid, generation: d.generation })
  const report = await post("/api/report", { session_id: sid, generation: d.generation })
  await post("/api/action-plan", { session_id: sid, generation: d.generation })
  return { sid, gen: d.generation, detailId: report.entries[0]?.candidate_id ?? null }
}

// Runs in the page: classify elements and read computed cursors.
const AUDIT = `(() => {
  // landing-page targets are handled by LandingPage's own click handler (LandingPage.tsx)
  const SEL = 'a[href], button, [role="button"], [role="link"], [role="tab"], summary, label[for], [data-nav], ' +
    '[data-name="Beyond wordmark"], [data-name="Get started — no account needed"], [data-name="Call to action"], [data-name="Main links"] > p'
  const reactProps = (el) => { const k = Object.keys(el).find((x) => x.startsWith("__reactProps$")); return k ? el[k] : null }
  const visible = (el) => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el)
    return r.width > 0 && r.height > 0 && s.visibility !== "hidden" && s.display !== "none" }
  const disabled = (el) => el.disabled === true || el.getAttribute("aria-disabled") === "true" || !!el.closest("[aria-disabled='true'], button:disabled")
  const isField = (el) => el.matches("textarea, input:not([type]), input[type=text], input[type=email], input[type=search], input[type=url], input[type=tel], input[type=number], input[type=password], [contenteditable='true']")
  const name = (el) => { let d = el.tagName.toLowerCase(); const dn = el.getAttribute("data-name"); if (dn) d += '[data-name="' + dn + '"]'
    const role = el.getAttribute("role"); if (role) d += '[role="' + role + '"]'; if (el.hasAttribute("data-nav")) d += "[data-nav]"; return d }
  // An onClick on a container that holds fields or other controls is event
  // delegation (App root, LandingPage root) or stopPropagation, not a control.
  const onlyStopsPropagation = (fn) => /^\\(?\\w*\\)?\\s*=>\\s*\\{?\\s*\\w+\\.stopPropagation\\(\\);?\\s*\\}?$/.test(String(fn).trim())
  const hasOnClick = (el) => { const f = reactProps(el)?.onClick; return typeof f === "function" && !onlyStopsPropagation(f) }
  const isDelegation = (el) => !el.matches(SEL) &&
    [...el.querySelectorAll("*")].some((x) => x.matches(SEL) || isField(x) || hasOnClick(x))
  const clickable = [...document.querySelectorAll("body *")].filter((el) => visible(el) &&
    (el.matches(SEL) || (hasOnClick(el) && !isDelegation(el))))
  const fails = [], ok = []
  for (const el of clickable) {
    const want = disabled(el) ? ["not-allowed", "default"] : ["pointer"]
    const checked = [el, ...el.querySelectorAll("*")].filter((x) => !isField(x) && visible(x))
    const bad = checked.filter((x) => !want.includes(getComputedStyle(x).cursor))
    const r = el.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2
    const under = cx >= 0 && cy >= 0 && cx < innerWidth && cy < innerHeight ? document.elementFromPoint(cx, cy) : null
    const underBad = under && el.contains(under) && !isField(under) && !want.includes(getComputedStyle(under).cursor)
    const label = name(el) + " “" + (el.innerText || el.getAttribute("aria-label") || "").trim().replace(/\\s+/g, " ").slice(0, 40) + "”"
    const how = el.matches(SEL) ? "selector" : "onClick"
    if (bad.length || underBad) fails.push({ el: label, how, expected: want[0], got: getComputedStyle(el).cursor,
      children: bad.slice(0, 3).map((x) => name(x) + "=" + getComputedStyle(x).cursor), under: under ? name(under) + "=" + getComputedStyle(under).cursor : null })
    else ok.push({ el: label, how, cursor: getComputedStyle(el).cursor })
  }
  const fields = [...document.querySelectorAll("textarea, input")].filter((x) => isField(x) && visible(x) && !x.disabled)
  for (const f of fields) { const c = getComputedStyle(f).cursor
    if (!["auto", "text"].includes(c)) fails.push({ el: name(f) + " (text field)", how: "field", expected: "text", got: c }) }
  return { clickable: clickable.length, fields: fields.length, fails, ok }
})()`

class Cdp {
  constructor(url) { this.ws = new WebSocket(url); this.id = 0; this.pending = new Map(); this.on = () => {} }
  open() { return new Promise((res, rej) => { this.ws.onopen = res; this.ws.onerror = rej
    this.ws.onmessage = (e) => { const m = JSON.parse(e.data)
      if (m.id && this.pending.has(m.id)) { const p = this.pending.get(m.id); this.pending.delete(m.id); m.error ? p.reject(new Error(m.error.message)) : p.resolve(m.result) }
      else if (m.method) this.on(m) } }) }
  send(method, params = {}) { const id = ++this.id; return new Promise((resolve, reject) => { this.pending.set(id, { resolve, reject }); this.ws.send(JSON.stringify({ id, method, params })) }) }
}

async function main() {
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), "beyond-cursor-"))
  const chrome = spawn(CHROME, [`--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`, "--headless", "--no-first-run",
    "--disable-background-networking", "--disable-component-update", "--disable-sync", "--no-pings", "about:blank"], { stdio: "ignore" })
  let failures = 0
  const report = []
  try {
    let page; for (let i = 0; i < 50 && !page; i++) { try { page = (await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json()).find((t) => t.type === "page") } catch {} await sleep(200) }
    const cdp = new Cdp(page.webSocketDebuggerUrl); await cdp.open()
    let inflight = 0
    cdp.on = (m) => { const p = m.params
      if (m.method === "Fetch.requestPaused") { const h = new URL(p.request.url).hostname
        cdp.send(["127.0.0.1", "localhost"].includes(h) ? "Fetch.continueRequest" : "Fetch.failRequest",
          ["127.0.0.1", "localhost"].includes(h) ? { requestId: p.requestId } : { requestId: p.requestId, errorReason: "BlockedByClient" }).catch(() => {}) }
      else if (m.method === "Network.requestWillBeSent") inflight++
      else if (m.method === "Network.loadingFinished" || m.method === "Network.loadingFailed") inflight = Math.max(0, inflight - 1) }
    for (const d of ["Page.enable", "Runtime.enable", "Network.enable"]) await cdp.send(d)
    await cdp.send("Fetch.enable", { patterns: [{ urlPattern: "*" }] })
    const evaluate = async (x) => (await cdp.send("Runtime.evaluate", { expression: x, returnByValue: true, awaitPromise: true })).result.value
    const goto = async (url) => { await cdp.send("Page.navigate", { url }); await sleep(300)
      for (let q = 0, t0 = Date.now(); Date.now() - t0 < 15000 && q < 900; q = inflight ? 0 : q + 100) await sleep(100) }

    let seeded = null
    try { seeded = await seed() } catch (e) { console.log(`(no backend data state: ${e.message})`) }
    const states = seeded ? ["empty", "data"] : ["empty"]
    for (const mode of MODES) {
      await cdp.send("Emulation.setDeviceMetricsOverride", { width: mode.width, height: mode.height, deviceScaleFactor: 1, mobile: mode.mobile })
      await cdp.send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-color-scheme", value: mode.scheme }] })
      for (const state of states) {
        for (const route of ROUTES) {
          await goto(BASE + "/")
          await evaluate(state === "data"
            ? `sessionStorage.setItem("beyond.v1", ${JSON.stringify(JSON.stringify({ session_id: seeded.sid, generation: seeded.gen, draft: DRAFT, submitted: DRAFT, run: null }))})`
            : `sessionStorage.clear()`)
          const url = route === "/opportunity" && state === "data" && seeded.detailId ? `${route}?id=${seeded.detailId}&g=${seeded.gen}` : route
          await goto(BASE + url)
          // hover each clickable centre once (real mouse move), then read cursors
          const centres = await evaluate(`[...document.querySelectorAll("a[href], button, [role=button], [role=link], [role=tab], [data-nav]")].slice(0, 60).map((e) => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2] }).filter(([x, y]) => x >= 0 && y >= 0 && x < innerWidth && y < innerHeight)`)
          for (const [x, y] of centres) await cdp.send("Input.dispatchMouseEvent", { type: "mouseMoved", x, y })
          const r = await evaluate(AUDIT)
          failures += r.fails.length
          report.push({ mode: mode.name, state, route, clickable: r.clickable, fields: r.fields, fails: r.fails, ok: r.ok })
          console.log(`${r.fails.length ? "FAIL" : "PASS"}  ${mode.name.padEnd(13)} ${state.padEnd(5)} ${route.padEnd(14)} clickable=${r.clickable} fields=${r.fields} fails=${r.fails.length}`)
          for (const f of r.fails.slice(0, 5)) console.log(`      ${f.el} [${f.how}] expected ${f.expected}, got ${f.got}${f.children?.length ? "; children " + f.children.join(", ") : ""}${f.under ? "; under mouse " + f.under : ""}`)
        }
      }
    }
  } finally { chrome.kill() }
  const out = process.env.REPORT || path.join(os.tmpdir(), "beyond-cursor-report.json")
  fs.writeFileSync(out, JSON.stringify(report, null, 2))
  console.log(`\n${failures === 0 ? "OK" : "FAILED"}: ${failures} failing element(s). Report: ${out}`)
  process.exit(failures === 0 ? 0 : 1)
}
main().catch((e) => { console.error(e); process.exit(2) })
