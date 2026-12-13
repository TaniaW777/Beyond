// F14 — Screen 08 Weekly Mission: an honest "not available" panel (spec rev 118
// §10 row 08). Weekly Mission generation is deferred.
import { act, render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { beforeEach, describe, expect, it, vi } from "vitest"

import App from "../App"
import { currentLocation } from "../navigation"
import type { Api } from "../session/pipeline"
import { SessionProvider } from "../session/SessionContext"

const api = new Proxy({}, { get: () => vi.fn(async () => ({})) }) as Api

async function renderMission() {
  window.history.replaceState({}, "", "/mission")
  let container!: HTMLElement
  await act(async () => {
    container = render(<SessionProvider api={api}><App /></SessionProvider>).container
  })
  return container
}

/** Text a user can see: elements inside a [hidden] ancestor are left out. */
function visibleText(root: HTMLElement): string {
  const parts: string[] = []
  const walk = (node: Node) => {
    if (node instanceof HTMLElement && node.hasAttribute("hidden")) return
    if (node.nodeType === Node.TEXT_NODE) parts.push(node.textContent ?? "")
    node.childNodes.forEach(walk)
  }
  walk(root)
  return parts.join(" ").replace(/\s+/g, " ")
}

beforeEach(() => {
  vi.stubGlobal("scrollTo", vi.fn())
})

describe("Screen 08 Weekly Mission", () => {
  it("shows one honest panel with the spec's text, in the existing guidance note", async () => {
    const container = await renderMission()
    const note = container.querySelector('[data-name="Guidance note"]')!
    expect(note.hasAttribute("hidden")).toBe(false)
    expect(visibleText(note as HTMLElement).trim())
      .toBe("Weekly Mission is planned for a later version. Nothing on this page is generated yet.")
  })

  it("keeps the header, the tabs and the page title", async () => {
    const container = await renderMission()
    const text = visibleText(container)
    expect(container.querySelector('[data-name="Session report tabs"]')).not.toBeNull()
    expect(text).toContain("Weekly Strategic Mission Report")
    expect(text).toContain("End session")
  })

  it("hides every sample section, the contents and the refresh button", async () => {
    const container = await renderMission()
    for (const name of ["Report contents", "This Week’s Top Priority", "Newly Discovered Opportunities",
                        "Immediate Actions This Week", "Momentum Builders", "Profile Evolution Check",
                        "Strategic Positioning Update", "Deadline Alerts · next 2–4 weeks",
                        "Opportunity Intelligence"]) {
      expect(container.querySelector(`[data-name="${name}"]`)!.hasAttribute("hidden")).toBe(true)
    }
    const text = visibleText(container)
    for (const sample of ["Maya", "86/100", "Refresh this week", "12 opportunity routes",
                          "Newly Discovered", "Deadline Alerts", "illustrate what to investigate"]) {
      expect(text).not.toContain(sample)
    }
  })

  it("links to the advisor and to the action plan", async () => {
    await renderMission()
    await userEvent.click(screen.getByText("Ask the advisor"))
    expect(currentLocation()).toBe("/advisor")
    await renderMission()
    await userEvent.click(screen.getAllByText("Open action plan").at(-1)!)
    expect(currentLocation()).toBe("/action-plan")
  })
})
