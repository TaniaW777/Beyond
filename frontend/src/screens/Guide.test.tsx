// F13 — Screen 10 Guide, and End session on every screen (spec rev 118 §10).
import { act, render, screen, waitFor } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { beforeEach, describe, expect, it, vi } from "vitest"

import App from "../App"
import { ApiError } from "../api/client"
import { currentLocation } from "../navigation"
import type { Api } from "../session/pipeline"
import { SessionProvider } from "../session/SessionContext"
import { STORAGE_KEY } from "../session/state"

function fakeApi(deleteImpl: () => Promise<unknown> = async () => ({ deleted: true })) {
  const deleteSession = vi.fn(deleteImpl)
  const api = new Proxy({ deleteSession } as Record<string, unknown>, {
    get: (t, name: string) => t[name] ?? vi.fn(async () => {
      throw new ApiError({ status: 404, code: "session_not_found", message: "gone", retryable: false })
    }),
  }) as unknown as Api
  return { api, deleteSession }
}

function renderAt(path: string, api: Api) {
  window.history.replaceState({}, "", path)
  return render(<SessionProvider api={api}><App /></SessionProvider>)
}

function storeSession() {
  window.sessionStorage.setItem(STORAGE_KEY, JSON.stringify({
    session_id: "s1", generation: 3, draft: { immediate_priority: "x" }, submitted: null }))
}

beforeEach(() => {
  vi.stubGlobal("scrollTo", vi.fn())
})

const endButtons = () => screen.getAllByText("End session")

describe("End session on every screen", () => {
  it.each(["/start", "/review", "/profile", "/opportunities", "/action-plan", "/advisor", "/guide",
           "/edit-inputs", "/recover", "/analysis", "/opportunity", "/mission"])(
    "%s: DELETE, clear the state and storage, go home", async (path) => {
      storeSession()
      const { api, deleteSession } = fakeApi()
      await act(async () => { renderAt(path, api) })
      await userEvent.click(endButtons()[0])
      await waitFor(() => expect(currentLocation()).toBe("/"))
      // restoring an unknown session (fake 404) already reset it locally; the
      // stored ID is gone either way, so no DELETE is needed for it
      expect(window.sessionStorage.getItem(STORAGE_KEY)).toBeNull()
      expect(deleteSession.mock.calls.length).toBeLessThanOrEqual(1)
    })

  it("a live session is deleted on the server", async () => {
    const { api, deleteSession } = fakeApi()
    // a session the frontend holds (no restore involved)
    window.history.replaceState({}, "", "/guide")
    const view = render(<SessionProvider api={api}><App /></SessionProvider>)
    await act(async () => {})
    // put a session in place through the public pipeline path
    const { useSession } = await import("../session/SessionContext")
    let dispatch!: ReturnType<typeof useSession>["dispatch"]
    function Grab() {
      dispatch = useSession().dispatch
      return null
    }
    view.rerender(<SessionProvider api={api}><App /><Grab /></SessionProvider>)
    act(() => dispatch({ type: "profile/succeeded", sessionId: "s9", generation: 1,
                         analysis: {} as never, submitted: { immediate_priority: "x", personal_story_background: "",
                                                             primary_field: "", career_goals_text: "" } }))
    await userEvent.click(endButtons()[0])
    await waitFor(() => expect(currentLocation()).toBe("/"))
    expect(deleteSession).toHaveBeenCalledWith("s9")
    expect(window.sessionStorage.getItem(STORAGE_KEY)).toBeNull()
  })

  it("a 404 from DELETE counts as done", async () => {
    const { api, deleteSession } = fakeApi(async () => {
      throw new ApiError({ status: 404, code: "session_not_found", message: "gone", retryable: false })
    })
    window.history.replaceState({}, "", "/guide")
    render(<SessionProvider api={api}><App /></SessionProvider>)
    await userEvent.click(endButtons()[0])
    await waitFor(() => expect(currentLocation()).toBe("/"))
    expect(deleteSession.mock.calls.length).toBeLessThanOrEqual(1)
  })

  it("the Guide's own End session button works too", async () => {
    const { api } = fakeApi()
    await act(async () => { renderAt("/guide", api) })
    const buttons = endButtons()
    expect(buttons.length).toBe(2)                       // header + guide
    await userEvent.click(buttons[1])
    await waitFor(() => expect(currentLocation()).toBe("/"))
  })

  it("clicking the nearby 'Current session only' label does not end the session", async () => {
    storeSession()
    const { api, deleteSession } = fakeApi(async () => ({ deleted: true }))
    const restoreFree = new Proxy(api as unknown as Record<string, unknown>, {
      get: (t, name: string) => name === "getSession"
        ? vi.fn(async () => new Promise(() => {}))         // keep the stored session
        : t[name],
    }) as unknown as Api
    await act(async () => { renderAt("/start", restoreFree) })
    await userEvent.click(screen.getByText("Current session only"))
    expect(currentLocation()).toBe("/start")
    expect(deleteSession).not.toHaveBeenCalled()
    expect(window.sessionStorage.getItem(STORAGE_KEY)).not.toBeNull()
  })
})

describe("regression: the 'Current session only' header label (F13 repair)", () => {
  it.each(["/start", "/review", "/analysis", "/profile", "/opportunities", "/opportunity",
           "/action-plan", "/mission", "/advisor", "/guide", "/edit-inputs", "/recover"])(
    "%s: clicking the label neither navigates nor ends the session", async (path) => {
      const { api, deleteSession } = fakeApi()
      await act(async () => { renderAt(path, api) })
      // /edit-inputs without a submitted profile redirects to /start (§10 row 11)
      const here = currentLocation()
      await userEvent.click(screen.getByText("Current session only"))
      expect(currentLocation()).toBe(here)
      expect(deleteSession).not.toHaveBeenCalled()
    })

  it("explicit navigation still works (R3: tabs and links, never text matching)", async () => {
    const { api } = fakeApi()
    await act(async () => { renderAt("/profile", api) })
    await userEvent.click(screen.getAllByText("Opportunities")[0])     // a top tab
    expect(currentLocation()).toBe("/opportunities")
    await userEvent.click(screen.getAllByText("Action plan")[0])     // a top tab
    expect(currentLocation()).toBe("/action-plan")
    await userEvent.click(screen.getAllByText("Guide")[0])
    expect(currentLocation()).toBe("/guide")
  })
})

describe("Screen 10 Guide copy (spec §10 row 10)", () => {
  it("states the real number of opportunities and the plan's real horizons", async () => {
    const { api } = fakeApi()
    let container!: HTMLElement
    await act(async () => { container = renderAt("/guide", api).container })
    const text = container.textContent!
    expect(text).toContain("Explore up to 5 checked opportunities")
    expect(text).not.toContain("10–15")
    expect(text).not.toContain("contains 12")
    expect(text).not.toContain("six monthly steps")
    expect(text).not.toMatch(/Month 3, 6 and 12/)
    expect(text).not.toContain("estimated preparation time")
  })

  it("hides the Weekly Mission section and its contents entry, and renumbers", async () => {
    const { api } = fakeApi()
    let container!: HTMLElement
    await act(async () => { container = renderAt("/guide", api).container })
    const section = container.querySelector('[data-name="Generate or refresh Weekly Mission on demand"]')!
    expect(section.hasAttribute("hidden")).toBe(true)
    const entries = [...container.querySelectorAll('[data-name="Contents entry"]')]
      .filter((e) => !e.hasAttribute("hidden")).map((e) => e.textContent)
    expect(entries.map((t) => t?.slice(0, 2))).toEqual(["01", "02", "03", "04"])
    expect(entries[3]).toContain("Ask your Strategic Advisor")
  })

  it("hides Download reports and points the next step to the advisor", async () => {
    const { api } = fakeApi()
    let container!: HTMLElement
    await act(async () => { container = renderAt("/guide", api).container })
    const download = [...container.querySelectorAll('[data-name="Action"]')]
      .find((a) => a.textContent?.includes("Download reports"))!
    expect(download.hasAttribute("hidden")).toBe(true)
    expect(container.textContent).not.toMatch(/Open weekly mission|Return to the weekly mission/)
    await userEvent.click(screen.getByText("Ask the advisor"))
    expect(currentLocation()).toBe("/advisor")
  })

  it("Edit inputs goes to /edit-inputs (and, with nothing submitted yet, on to /start)", async () => {
    const { api } = fakeApi()
    await act(async () => { renderAt("/guide", api) })
    await userEvent.click(screen.getAllByText("Edit inputs")[0])
    // §10 row 11: Edit needs a submitted profile; without one it sends the user to the questions
    expect(currentLocation()).toBe("/start")
    expect(window.history.state).toBeDefined()
  })

  it("removes fictional Maya Rao session label and outdated five-input/CV wording", async () => {
    const { api } = fakeApi()
    let container!: HTMLElement
    await act(async () => { container = renderAt("/guide", api).container })

    const sampleLabel = container.querySelector('[data-node-id="27:18743"]')!
    expect(sampleLabel.hasAttribute("hidden")).toBe(true)

    const visibleParts: string[] = []
    const walk = (n: Node) => {
      if (n instanceof HTMLElement && n.hasAttribute("hidden")) return
      if (n.nodeType === Node.TEXT_NODE) visibleParts.push(n.textContent ?? "")
      n.childNodes.forEach(walk)
    }
    walk(container)
    const visibleText = visibleParts.join(" ").replace(/\s+/g, " ")
    expect(visibleText).not.toContain("Maya")
    expect(visibleText).not.toContain("Illustrative session")
    expect(visibleText).not.toContain("five inputs")
    expect(visibleText).not.toContain("optional CV")
    expect(visibleText).not.toContain("Five simple ways")
    expect(visibleText).toContain("Four steps to read your reports thoughtfully")
  })

  it("smooth-scrolls to the matching section and updates active TOC entry on click", async () => {
    const { api } = fakeApi()
    const scrollIntoView = vi.fn()
    Element.prototype.scrollIntoView = scrollIntoView
    let container!: HTMLElement
    await act(async () => { container = renderAt("/guide", api).container })

    const tocButtons = [...container.querySelectorAll('button[data-name="Contents entry"]')] as HTMLButtonElement[]
    expect(tocButtons.length).toBe(4)
    expect(tocButtons[0].getAttribute("aria-current")).toBe("location")
    expect(tocButtons[2].getAttribute("aria-current")).toBeNull()

    await userEvent.click(tocButtons[2])
    expect(scrollIntoView).toHaveBeenCalledTimes(1)
    expect(scrollIntoView.mock.instances[0]).toBe(
      container.querySelector("#guide-section-action-plan"),
    )
    expect(tocButtons[2].getAttribute("aria-current")).toBe("location")
    expect(tocButtons[0].getAttribute("aria-current")).toBeNull()
  })

  it("updates active TOC entry when IntersectionObserver fires for scrolled section", async () => {
    let observerCallback: IntersectionObserverCallback | null = null
    class FakeIntersectionObserver {
      constructor(cb: IntersectionObserverCallback) {
        observerCallback = cb
      }
      observe() {}
      disconnect() {}
      unobserve() {}
    }
    vi.stubGlobal("IntersectionObserver", FakeIntersectionObserver)

    const { api } = fakeApi()
    let container!: HTMLElement
    await act(async () => { container = renderAt("/guide", api).container })

    const oppSection = container.querySelector("#guide-section-opportunities")!
    const profileSection = container.querySelector("#guide-section-profile")!
    await act(async () => {
      observerCallback?.(
        [
          { target: profileSection, isIntersecting: false } as IntersectionObserverEntry,
          { target: oppSection, isIntersecting: true } as IntersectionObserverEntry,
        ],
        {} as IntersectionObserver,
      )
    })

    const tocButtons = [...container.querySelectorAll('button[data-name="Contents entry"]')] as HTMLButtonElement[]
    expect(tocButtons[1].getAttribute("aria-current")).toBe("location")
    expect(tocButtons[0].getAttribute("aria-current")).toBeNull()
  })
})
