// F4 — Screen 02 Review (spec rev 118 §10 row 02; CV upload deferred, D2).
import { act, render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { beforeEach, describe, expect, it, vi } from "vitest"

import App from "../App"
import { AI_DISCLOSURE } from "../copy"
import { EMPTY_DRAFT, MESSAGES, type ProfileDraft } from "../forms/profile"
import { currentLocation } from "../navigation"
import type { Api } from "../session/pipeline"
import { SessionProvider } from "../session/SessionContext"
import { STORAGE_KEY } from "../session/state"
import profile from "../test/fixtures/api/profile.json"

const FULL: ProfileDraft = {
  personal_story_background: "I build small ML projects.\nI mentor peers.",
  primary_field: "Machine Learning",
  career_goals_text: "Lead applied ML research for public-interest work.",
  immediate_priority: "A fully funded Master's in ML/AI",
}

function makeApi(submit?: () => Promise<unknown>) {
  const submitProfile = vi.fn(submit ?? (async () => profile))
  // R2: the session is created before the profile request
  const createSession = vi.fn(async () => ({ session_id: "s-new", expires_in_s: 3600, generation: 0 }))
  const api = new Proxy({ submitProfile, createSession } as Record<string, unknown>, {
    get: (t, name: string) => t[name] ?? vi.fn(() => new Promise(() => {})),   // later stages wait
  }) as unknown as Api
  return { api, submitProfile }
}

async function renderReview(draft: Partial<ProfileDraft>, api = makeApi().api) {
  window.sessionStorage.setItem(STORAGE_KEY, JSON.stringify({
    session_id: null, generation: 0, draft: { ...EMPTY_DRAFT, ...draft }, submitted: null }))
  window.history.replaceState({}, "", "/review")
  let container!: HTMLElement
  await act(async () => {
    container = render(<SessionProvider api={api}><App /></SessionProvider>).container
  })
  return container
}

/** Text a user can see: elements inside a [hidden] ancestor are left out. */
function visibleText(root: Element): string {
  const parts: string[] = []
  const walk = (node: Node) => {
    if (node instanceof HTMLElement && node.hasAttribute("hidden")) return
    if (node.nodeType === Node.TEXT_NODE) parts.push(node.textContent ?? "")
    node.childNodes.forEach(walk)
  }
  walk(root)
  return parts.join(" ").replace(/\s+/g, " ")
}

const begin = () => screen.getByRole("button", { name: /Begin analysis/ })

beforeEach(() => {
  vi.stubGlobal("scrollTo", vi.fn())
})

describe("Screen 02 Review", () => {
  it("shows the user's answers read-only in the existing boxes", async () => {
    const container = await renderReview(FULL)
    const shown = (f: string) => container.querySelector(`[data-answer="${f}"]`)!
    expect(shown("personal_story_background").textContent).toBe(FULL.personal_story_background)
    expect(shown("primary_field").textContent).toBe("Machine Learning")
    expect(shown("career_goals_text").textContent).toBe(FULL.career_goals_text)
    expect(shown("immediate_priority").textContent).toBe(FULL.immediate_priority)
    expect(shown("primary_field").closest('[data-name="Text input"]')).not.toBeNull()
    expect(container.querySelectorAll("textarea, input").length).toBe(0)        // read-only
  })

  it("an unanswered field says 'Not provided'", async () => {
    const container = await renderReview({ immediate_priority: FULL.immediate_priority })
    expect(container.querySelector('[data-answer="primary_field"]')!.textContent).toBe("Not provided")
  })

  it("no sample content is visible", async () => {
    const container = await renderReview(FULL)
    const text = visibleText(container)
    for (const sample of ["Maya", "Example CV", "illustrative session", "Replace file",
                          "example answers", "download reports", "weekly mission"]) {
      expect(text.toLowerCase()).not.toContain(sample.toLowerCase())
    }
  })

  it("the CV box says upload isn't available", async () => {
    const container = await renderReview(FULL)
    const area = container.querySelector('[data-name="Upload area"]')!
    expect(area.getAttribute("aria-disabled")).toBe("true")
    expect(visibleText(area)).toContain("No CV")
    expect(visibleText(area)).toContain("CV upload is coming later")
  })

  it("Begin analysis submits the draft, starts the pipeline and goes to /analysis", async () => {
    const { api, submitProfile } = makeApi()
    await renderReview(FULL, api)
    expect(begin()).toHaveProperty("disabled", false)
    await userEvent.click(begin())
    expect(currentLocation()).toBe("/analysis")
    expect(submitProfile).toHaveBeenCalledTimes(1)
    expect(submitProfile).toHaveBeenCalledWith({
      immediate_priority: FULL.immediate_priority,
      personal_story_background: FULL.personal_story_background,
      target_fields_specializations: ["Machine Learning"],
      career_goals: [FULL.career_goals_text],
    }, "s-new")
  })

  it("Begin is disabled while a run is in progress (no duplicate submission)", async () => {
    const { api, submitProfile } = makeApi(() => new Promise(() => {}))
    await renderReview(FULL, api)
    await userEvent.click(begin())
    window.history.replaceState({}, "", "/review")
    window.dispatchEvent(new PopStateEvent("popstate"))
    await act(async () => {})
    expect(begin()).toHaveProperty("disabled", true)
    await userEvent.click(begin())
    expect(submitProfile).toHaveBeenCalledTimes(1)
  })

  it("an invalid draft disables Begin and says why", async () => {
    const { api, submitProfile } = makeApi()
    await renderReview({ ...FULL, immediate_priority: "MSc" }, api)
    expect(begin()).toHaveProperty("disabled", true)
    expect(screen.getByRole("alert").textContent).toBe(MESSAGES.priorityTooShort)
    await userEvent.click(begin())
    expect(submitProfile).not.toHaveBeenCalled()
    expect(currentLocation()).toBe("/review")
  })

  it("an empty draft shows 'Nothing to review yet'", async () => {
    const container = await renderReview({})
    const note = container.querySelector('[data-name="Guidance note"]')!
    expect(note.hasAttribute("hidden")).toBe(false)
    expect(visibleText(note)).toContain("Nothing to review yet")
    expect(begin()).toHaveProperty("disabled", true)
    expect(screen.queryByRole("alert")).toBeNull()
  })

  it("the note is hidden when there are answers", async () => {
    const container = await renderReview(FULL)
    expect(container.querySelector('[data-name="Guidance note"]')!.hasAttribute("hidden")).toBe(true)
  })

  it("Edit answers goes back to /start", async () => {
    await renderReview(FULL)
    await userEvent.click(screen.getByRole("button", { name: /Edit answers/ }))
    expect(currentLocation()).toBe("/start")
  })

  it("shows the approved AI disclosure under the buttons", async () => {
    await renderReview(FULL)
    expect(screen.getByText(AI_DISCLOSURE)).toBeTruthy()
  })

  it("non-blocking notices show for a thin profile", async () => {
    await renderReview({ immediate_priority: FULL.immediate_priority })
    expect(screen.getByText(MESSAGES.noticeShortStory)).toBeTruthy()
    expect(screen.getByText(MESSAGES.noticeNoField)).toBeTruthy()
  })

  it("clicking the user's own text never triggers the click-text navigation", async () => {
    const container = await renderReview({ ...FULL, personal_story_background: "Ask the advisor about the guide" })
    await userEvent.click(container.querySelector('[data-answer="personal_story_background"]')!)
    expect(currentLocation()).toBe("/review")
  })
})
