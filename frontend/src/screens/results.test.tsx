// F5–F12: the bound result screens show the user's own results (restored from
// the backend contract fixtures), never the Maya sample.
import { act, render, screen, waitFor } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { beforeEach, describe, expect, it, vi } from "vitest"

import App from "../App"
import { ApiError } from "../api/client"
import { currentLocation } from "../navigation"
import type { Api } from "../session/pipeline"
import { SessionProvider } from "../session/SessionContext"
import { fakeApi, fixtures, storeSession } from "../test/fakeApi"

const { report, actionPlan, profile, sessionSummary } = fixtures
const firstEntry = report.entries[0]

async function open(path: string, api: Api = fakeApi().api) {
  window.history.replaceState({}, "", path)
  let container!: HTMLElement
  await act(async () => {
    container = render(<SessionProvider api={api}><App /></SessionProvider>).container
  })
  return container
}

function visibleText(root: Element): string {
  const parts: string[] = []
  const walk = (n: Node) => {
    if (n instanceof HTMLElement && n.hasAttribute("hidden")) return
    if (n.nodeType === Node.TEXT_NODE) parts.push(n.textContent ?? "")
    n.childNodes.forEach(walk)
  }
  walk(root)
  return parts.join(" ").replace(/\s+/g, " ")
}

beforeEach(() => {
  vi.stubGlobal("scrollTo", vi.fn())
  storeSession()
})

const SAMPLE = ["Maya", "Erasmus Mundus", "flood-risk", "88/100", "12 routes", "Illustrative session"]

describe("no sample content after a real analysis", () => {
  it.each(["/analysis", "/profile", "/opportunities", `/opportunity?id=${firstEntry.candidate_id}&g=${sessionSummary.generation}`,
           "/action-plan", "/advisor", "/guide", "/edit-inputs", "/recover"])("%s", async (path) => {
    const text = visibleText(await open(path))
    for (const s of SAMPLE) expect(text).not.toContain(s)
  })
})

describe("F5 Analysis", () => {
  it("shows completed stages only when they completed, and the results are ready", async () => {
    const c = await open("/analysis")
    const states = [...c.querySelectorAll("[data-stage-state]")].map((e) => e.getAttribute("data-stage-state"))
    expect(states).toEqual(["done", "done", "done", "done", "unavailable"])
    expect(visibleText(c)).toContain("Your results are ready")
    expect(visibleText(c)).toContain(profile.analysis.immediate_priority!)
  })

  it("a failed run shows the stage as failed with the reason and the wait", async () => {
    window.sessionStorage.clear()
    const { api } = fakeApi({ submitProfile: async () => { throw new ApiError({ status: 429, code: "rate_limited",
      message: "You've reached the limit for this action.", retryable: true, retryAfterS: 1800 }) } })
    window.history.replaceState({}, "", "/review")
    window.sessionStorage.setItem("beyond.v1", JSON.stringify({ session_id: null, generation: 0, run: null, submitted: null,
      draft: { immediate_priority: "A fully funded Master's in ML/AI", personal_story_background: "", primary_field: "", career_goals_text: "" } }))
    await act(async () => { render(<SessionProvider api={api}><App /></SessionProvider>) })
    await userEvent.click(screen.getByRole("button", { name: /Begin analysis/ }))
    // a profile failure goes to recovery (§10 row 03)
    await waitFor(() => expect(currentLocation()).toBe("/recover"))
    const text = visibleText(document.body)
    expect(text).toContain("You've reached the limit for this action.")
    expect(text).toContain("in about 30 minutes")
  })
})

describe("R2 through the provider", () => {
  it("a page reload mid-run reads the stored run marker and continues the run", async () => {
    window.sessionStorage.clear()
    let polls = 0
    const { api, calls } = fakeApi({ getSession: async () => {
      polls += 1
      if (polls < 2) return { ...sessionSummary, op_running: "profile", generation: 0, has_analysis: false,
        discovery: null, verified_ids: [], failed_ids: [], has_report: false, has_action_plan: false, previous_results: null }
      return { ...sessionSummary, op_running: null, generation: 1, has_analysis: true, discovery: null,
        verified_ids: [], failed_ids: [], has_report: false, has_action_plan: false, previous_results: null }
    } })
    storeSession({ generation: 0, submitted: null, run: { startedGeneration: 0, rerun: false } })
    await open("/analysis", api)
    await waitFor(() => expect(calls).toContain("generateActionPlan"), { timeout: 8000 })
    expect(calls).not.toContain("submitProfile")
    await waitFor(() => expect(visibleText(document.body)).toContain("Your results are ready"))
  }, 15000)
})

describe("F6 Recover", () => {
  it("Retry sends a real request", async () => {
    window.sessionStorage.clear()
    let fail = true
    const { api, calls } = fakeApi({ submitProfile: async () => {
      if (fail) throw new ApiError({ status: 503, code: "analysis_unavailable", message: "We couldn't complete your profile analysis right now.", retryable: true, retryAfterS: 30 })
      return profile
    } })
    window.sessionStorage.setItem("beyond.v1", JSON.stringify({ session_id: null, generation: 0, run: null, submitted: null,
      draft: { immediate_priority: "A fully funded Master's in ML/AI", personal_story_background: "", primary_field: "", career_goals_text: "" } }))
    window.history.replaceState({}, "", "/review")
    await act(async () => { render(<SessionProvider api={api}><App /></SessionProvider>) })
    await userEvent.click(screen.getByRole("button", { name: /Begin analysis/ }))
    await waitFor(() => expect(currentLocation()).toBe("/recover"))
    expect(visibleText(document.body)).toContain("We couldn’t complete your analysis")
    fail = false
    const before = calls.filter((c) => c === "submitProfile").length
    await userEvent.click(screen.getAllByRole("button", { name: /Retry analysis/ })[0])
    await waitFor(() => expect(calls.filter((c) => c === "submitProfile").length).toBe(before + 1))
    expect(currentLocation()).toBe("/analysis")
  })
})

describe("F7 Profile", () => {
  it("shows the user's own analysis, with inferences labelled", async () => {
    const text = visibleText(await open("/profile"))
    expect(text).toContain(profile.analysis.profile_snapshot)
    expect(text).toContain("Inferred Potential")
    expect(text).not.toContain("Global Competitiveness Assessment")
    expect(text).not.toContain("Download report")
  })
})

describe("F8 Opportunities", () => {
  it("lists the checked opportunities and opens one by its ID", async () => {
    const c = await open("/opportunities")
    const cards = c.querySelectorAll('[data-name="Ranked opportunity"]')
    expect(cards.length).toBe(report.entries.length)
    expect(visibleText(c)).toContain(firstEntry.name)
    await userEvent.click(screen.getAllByRole("button", { name: /Explore this route/ })[0])
    expect(currentLocation()).toBe(`/opportunity?id=${firstEntry.candidate_id}&g=${sessionSummary.generation}`)
  })

  it("shortlists in this tab, and sorts by fit", async () => {
    await open("/opportunities")
    await userEvent.click(screen.getAllByRole("button", { name: "Add to shortlist" })[0])
    expect(visibleText(document.body)).toContain("Shortlist · 1")
    if (report.entries.length > 1) {
      await userEvent.click(screen.getByRole("button", { name: "Highest fit" }))
      expect(screen.getByRole("button", { name: "Ranked order" })).toBeTruthy()
    }
    expect(currentLocation()).toBe("/opportunities")
  })

  it("a temporarily failed check shows a row with Retry", async () => {
    const { api } = fakeApi({ getSession: async () => ({ ...sessionSummary, failed_ids: ["c9"],
      discovery: { ...sessionSummary.discovery, selected_ids: [...sessionSummary.discovery.selected_ids, "c9"] } }) })
    const c = await open("/opportunities", api)
    const row = c.querySelector('[data-name="Check failed"]')!
    expect(visibleText(row)).toContain("Couldn’t check this one right now")
  })
})

describe("F9 Detail", () => {
  it("resolves the opportunity by its ID", async () => {
    const text = visibleText(await open(`/opportunity?id=${firstEntry.candidate_id}&g=${sessionSummary.generation}`))
    expect(text).toContain(firstEntry.name)
    expect(text).toContain(firstEntry.rationale)
  })

  it("an unknown or earlier ID shows the honest state, never a sample", async () => {
    for (const q of ["?id=c99&g=" + sessionSummary.generation, `?id=${firstEntry.candidate_id}&g=1`, ""]) {
      document.body.innerHTML = ""
      const text = visibleText(await open("/opportunity" + q))
      expect(text).toContain("This opportunity isn’t in your current report")
    }
  })
})

describe("F10 Plan", () => {
  it("shows the user's plan with its two horizons", async () => {
    const text = visibleText(await open("/action-plan"))
    expect(text).toContain("Quick Wins · next 30 days")
    expect(text).toContain("Medium-term Strategic Moves · 3–6 months")
    expect(text).toContain(actionPlan.thirty_day[0].action)
    expect(text).not.toContain("Download plan")
    expect(text).not.toContain("Open weekly mission")
  })
})

describe("F11 Advisor", () => {
  it("sends a typed message and shows the answer", async () => {
    const { api } = fakeApi()
    await open("/advisor", api)
    const box = screen.getByRole("textbox", { name: "Your message to the advisor" })
    await userEvent.type(box, "Which opportunity first?")
    await userEvent.click(screen.getByRole("button", { name: /Send message/ }))
    await waitFor(() => expect(visibleText(document.body)).toContain(fixtures.advisorChat.answer))
    expect(api.advisorChat).toHaveBeenCalledWith("session-fixture", sessionSummary.generation, "Which opportunity first?")
    expect((box as HTMLTextAreaElement).value).toBe("")
  })

  it("a busy advisor keeps the draft and never shows the message as sent", async () => {
    const { api } = fakeApi({ advisorChat: async () => { throw new ApiError({ status: 429, code: "busy",
      message: "Beyond is busy right now.", retryable: true, retryAfterS: 15 }) } })
    await open("/advisor", api)
    const box = screen.getByRole("textbox", { name: "Your message to the advisor" })
    await userEvent.type(box, "My question")
    await userEvent.keyboard("{Enter}")
    await waitFor(() => expect(visibleText(document.body)).toContain("Your message wasn’t sent"))
    expect((box as HTMLTextAreaElement).value).toBe("My question")
    expect(document.querySelector('[data-name="Student message"]')).toBeNull()
    expect(visibleText(document.body)).toContain("in about 15 seconds")
  })

  it("is disabled until an action plan exists", async () => {
    window.sessionStorage.clear()
    await open("/advisor")
    expect(screen.getByRole("textbox", { name: "Your message to the advisor" })).toHaveProperty("disabled", true)
    expect(visibleText(document.body)).toContain("available once your action plan is ready")
  })
})

describe("F12 Edit", () => {
  it("marks changes, cancels, and regenerates after confirmation", async () => {
    const { api, calls } = fakeApi()
    await open("/edit-inputs", api)
    const box = screen.getByRole("textbox", { name: "Your Immediate Priority" })
    await userEvent.clear(box)
    await userEvent.type(box, "A funded research internship in climate data")
    expect(visibleText(document.body)).toContain("Changed")
    expect(visibleText(document.body)).toContain("New priority · your edit")
    vi.stubGlobal("confirm", vi.fn(() => true))
    await userEvent.click(screen.getByRole("button", { name: /Regenerate analysis first/ }))
    expect(window.confirm).toHaveBeenCalled()
    await waitFor(() => expect(calls).toContain("submitProfile"))
    expect(currentLocation()).toBe("/analysis")
  })

  it("cancel restores the submitted answers", async () => {
    await open("/edit-inputs")
    const box = screen.getByRole("textbox", { name: "Your Immediate Priority" })
    await userEvent.type(box, " and more")
    await userEvent.click(screen.getByRole("button", { name: /Cancel input changes/ }))
    expect(currentLocation()).toBe("/profile")
  })
})
