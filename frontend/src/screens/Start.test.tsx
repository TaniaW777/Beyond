// F3 — Screen 01 Start (spec rev 118 §10 row 01; CV upload deferred, D2).
import { render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { beforeEach, describe, expect, it, vi } from "vitest"

import App from "../App"
import { AI_DISCLOSURE } from "../copy"
import { MESSAGES } from "../forms/profile"
import { currentLocation } from "../navigation"
import type { Api } from "../session/pipeline"
import { SessionProvider } from "../session/SessionContext"
import { STORAGE_KEY } from "../session/state"

const api = new Proxy({}, { get: () => vi.fn(async () => ({})) }) as Api

function renderStart() {
  window.history.replaceState({}, "", "/start")
  return render(<SessionProvider api={api}><App /></SessionProvider>)
}

const box = (label: string) => screen.getByRole("textbox", { name: label })

beforeEach(() => {
  vi.stubGlobal("scrollTo", vi.fn())
})

describe("Screen 01 Start", () => {
  it("has four real text inputs in the existing boxes, with the example lines as placeholders", () => {
    renderStart()
    expect(box("Tell Us Your Story")).toHaveProperty("placeholder", "I’m curious about… I’m proud of… One day, I’d love to…")
    expect(box("Primary Field of Interest")).toHaveProperty("placeholder", "What field would you like to explore?")
    expect(box("Career Goals")).toHaveProperty("placeholder", "In the longer term, I would love to…")
    expect(box("Your Immediate Priority")).toHaveProperty("placeholder", "Right now, I’m looking for…")
    for (const name of ["Tell Us Your Story", "Your Immediate Priority"]) {
      expect(box(name).closest('[data-name="Text input"]')).not.toBeNull()   // inside the Figma box
    }
  })

  it("typing updates the draft and keeps it in sessionStorage", async () => {
    renderStart()
    await userEvent.type(box("Your Immediate Priority"), "A funded Master's")
    expect(box("Your Immediate Priority")).toHaveProperty("value", "A funded Master's")
    const stored = JSON.parse(window.sessionStorage.getItem(STORAGE_KEY)!)
    expect(stored.draft.immediate_priority).toBe("A funded Master's")
  })

  it("Begin with no priority shows the message under the field and stays here", async () => {
    renderStart()
    await userEvent.click(screen.getByRole("button", { name: /Begin my analysis/ }))
    expect(screen.getByRole("alert").textContent).toBe(MESSAGES.priorityEmpty)
    expect(box("Your Immediate Priority").getAttribute("aria-invalid")).toBe("true")
    expect(currentLocation()).toBe("/start")              // not App's old /analysis jump
  })

  it("messages appear only after a first attempt, and update while typing", async () => {
    renderStart()
    await userEvent.type(box("Your Immediate Priority"), "MSc")
    expect(screen.queryByRole("alert")).toBeNull()
    await userEvent.click(screen.getByRole("button", { name: /Begin my analysis/ }))
    expect(screen.getByRole("alert").textContent).toBe(MESSAGES.priorityTooShort)
    await userEvent.type(box("Your Immediate Priority"), " in data science abroad")
    expect(screen.queryByRole("alert")).toBeNull()
  })

  it("over-long story, field and goals are blocked with their own messages", async () => {
    renderStart()
    const long = (n: number) => "a".repeat(n)
    await userEvent.click(box("Your Immediate Priority"))
    await userEvent.paste("A funded Master's in data science")
    await userEvent.click(box("Tell Us Your Story"))
    await userEvent.paste(long(6_001))
    await userEvent.click(box("Primary Field of Interest"))
    await userEvent.paste(long(121))
    await userEvent.click(box("Career Goals"))
    await userEvent.paste(long(2_001))
    await userEvent.click(screen.getByRole("button", { name: /Begin my analysis/ }))
    expect(screen.getAllByRole("alert").map((a) => a.textContent)).toEqual([
      MESSAGES.storyTooLong, MESSAGES.fieldTooLong, MESSAGES.goalsTooLong])
    expect(currentLocation()).toBe("/start")
  })

  it("a valid draft goes to /review; only the priority is required", async () => {
    renderStart()
    await userEvent.type(box("Your Immediate Priority"), "A funded Master's in data science")
    await userEvent.click(screen.getByRole("button", { name: /Begin my analysis/ }))
    expect(currentLocation()).toBe("/review")
  })

  it("shows the AI provider disclosure under the button, without CV statements (D2)", () => {
    renderStart()
    const line = screen.getByText(AI_DISCLOSURE)
    expect(line).toBeTruthy()
    expect(AI_DISCLOSURE).toContain("Groq")
    expect(AI_DISCLOSURE).not.toMatch(/CV/)
  })

  it("the CV upload box says honestly that upload isn't available", () => {
    const { container } = renderStart()
    const area = container.querySelector('[data-name="Upload area"]')!
    expect(area.getAttribute("aria-disabled")).toBe("true")
    expect(area.textContent).toContain("CV upload is coming later")
    expect(container.textContent).not.toContain("Drop your CV here")
    expect(container.querySelector('input[type="file"]')).toBeNull()
  })

  it("clicking inside the form never triggers the click-text navigation", async () => {
    renderStart()
    await userEvent.click(screen.getByText("Your Immediate Priority"))
    await userEvent.click(box("Career Goals"))
    expect(currentLocation()).toBe("/start")
  })

  it("the button is reachable with the keyboard", async () => {
    renderStart()
    box("Your Immediate Priority").focus()
    await userEvent.keyboard("A funded Master's in data science")
    await userEvent.tab()
    expect(document.activeElement?.textContent).toContain("Begin my analysis")
    await userEvent.keyboard("{Enter}")
    expect(currentLocation()).toBe("/review")
  })
})
