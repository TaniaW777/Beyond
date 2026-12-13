import { act, render } from "@testing-library/react"
import React from "react"
import { beforeEach, describe, expect, it, vi } from "vitest"

import App from "./App"
import LandingPage from "./LandingPage"
import { currentLocation, go } from "./navigation"
import type { Api } from "./session/pipeline"
import { SessionProvider } from "./session/SessionContext"
import Start from "./screens/17175"
import Review from "./screens/17249"
import Analysis from "./screens/17333"
import Profile from "./screens/17407"
import Opportunities from "./screens/17594"
import OpportunityDetail from "./screens/17993"
import ActionPlan from "./screens/18160"
import WeeklyMission from "./screens/18376"
import AdvisorChat from "./screens/18615"
import ManagementGuide from "./screens/18730"
import EditInputs from "./screens/18870"
import RecoverAndContinue from "./screens/18992"

const noApi = new Proxy({}, { get: () => vi.fn(async () => { throw new Error("no API in this test") }) }) as Api

function at(location: string) {
  window.history.replaceState({}, "", location)
}

function renderApp() {
  return render(<SessionProvider api={noApi}><App /></SessionProvider>)
}

beforeEach(() => {
  vi.stubGlobal("scrollTo", vi.fn())
})

describe("every route renders its approved screen unchanged (F2)", () => {
  const routes: [string, React.ComponentType][] = [
    ["/", LandingPage], ["/start", Start], ["/review", Review], ["/analysis", Analysis],
    ["/profile", Profile], ["/opportunities", Opportunities], ["/opportunity", OpportunityDetail],
    ["/action-plan", ActionPlan], ["/mission", WeeklyMission], ["/advisor", AdvisorChat],
    ["/guide", ManagementGuide], ["/edit-inputs", EditInputs], ["/recover", RecoverAndContinue],
  ]
  it.each(routes)("%s", (path, Screen) => {
    at(path)
    const viaApp = renderApp().container.firstElementChild!.innerHTML   // inside App's click wrapper
    // bound screens (F3+) read the session, so the bare render needs a provider too
    const alone = render(<SessionProvider api={noApi}><Screen /></SessionProvider>).container.innerHTML
    expect(viaApp).toBe(alone)
  })
})

describe("router with query strings (spec §9.3)", () => {
  it("keeps the query string and still matches routes by path", () => {
    at("/opportunity?id=c3&g=7")
    const { container } = renderApp()
    expect(currentLocation()).toBe("/opportunity?id=c3&g=7")
    expect(container.textContent).toContain("A CLOSER LOOK")
  })

  it("go() to another query string navigates; to the same location only scrolls", () => {
    at("/opportunity?id=c3&g=7")
    renderApp()
    const before = window.history.length
    act(() => go("/opportunity?id=c4&g=7"))
    expect(currentLocation()).toBe("/opportunity?id=c4&g=7")
    expect(window.history.length).toBe(before + 1)
    act(() => go("/opportunity?id=c4&g=7"))
    expect(window.history.length).toBe(before + 1)
    expect(window.scrollTo).toHaveBeenCalled()
  })

  it("re-renders on popstate, including a change of path", () => {
    at("/start")
    const { container } = renderApp()
    expect(container.textContent).toContain("BEGIN WITH YOUR STORY")
    act(() => go("/review"))
    expect(container.textContent).toContain("READY WHEN YOU ARE")
    act(() => {
      window.history.back()
      at("/start")
      window.dispatchEvent(new PopStateEvent("popstate"))
    })
    expect(container.textContent).toContain("BEGIN WITH YOUR STORY")
  })

  it("an unknown path shows the not-found page", () => {
    at("/nowhere?x=1")
    expect(renderApp().container.textContent).toContain("PAGE NOT FOUND")
  })

  it("trailing slashes are normalized", () => {
    at("/start/")
    expect(renderApp().container.textContent).toContain("BEGIN WITH YOUR STORY")
  })
})

describe("session provider on page load (spec §6.4)", () => {
  it("restores a stored session with GETs only", async () => {
    const calls: string[] = []
    const api = new Proxy({}, { get: (_t, name: string) => vi.fn(async () => {
      calls.push(name)
      if (name === "getSession") throw Object.assign(new Error("gone"), {})
      return {}
    }) }) as Api
    window.sessionStorage.setItem("beyond.v1", JSON.stringify({
      session_id: "s1", generation: 2, draft: { immediate_priority: "Saved answer" }, submitted: null }))
    at("/start")
    await act(async () => {
      render(<SessionProvider api={api}><App /></SessionProvider>)
    })
    expect(calls).toEqual(["getSession"])
    expect(calls.every((c) => c.startsWith("get"))).toBe(true)
  })

  it("without a stored session nothing is requested", async () => {
    const spy = vi.fn()
    const api = new Proxy({}, { get: () => spy }) as Api
    at("/start")
    await act(async () => {
      render(<SessionProvider api={api}><App /></SessionProvider>)
    })
    expect(spy).not.toHaveBeenCalled()
  })
})
