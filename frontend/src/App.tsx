import React, { Component, type ErrorInfo, type ReactNode } from "react"
import LandingPage from "./LandingPage"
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

function normalizePath(rawPath: string): string {
  const p = rawPath.replace(/\/+$/, "")
  return p === "" ? "/" : p
}

const routes: Record<string, React.ComponentType<{
  onNavigate?: (path: string) => void
}>> = {
  "/": LandingPage,
  "/start": Start,
  "/app": Start,
  "/review": Review,
  "/analysis": Analysis,
  "/analysis-in-progress": Analysis,
  "/profile": Profile,
  "/strategic-analysis": Profile,
  "/strategic-profile-analysis": Profile,
  "/opportunities": Opportunities,
  "/opportunity-scout": Opportunities,
  "/personalized-opportunity-scout": Opportunities,
  "/opportunity": OpportunityDetail,
  "/action-plan": ActionPlan,
  "/mission": WeeklyMission,
  "/advisor": AdvisorChat,
  "/guide": ManagementGuide,
  "/edit-inputs": EditInputs,
  "/recover": RecoverAndContinue,
}

const clickRoutes: Array<[RegExp, string]> = [
  [/begin (my )?analysis/i, "/analysis"],
  [/strategic analysis|profile analysis/i, "/profile"],
  [/explore opportunities|opportunit(y|ies)$/i, "/opportunities"],
  [/explore this route|erasmus mundus|view full report/i, "/opportunity"],
  [/open action plan|action plan$/i, "/action-plan"],
  [/weekly mission|open weekly mission/i, "/mission"],
  [/advisor|ask anything/i, "/advisor"],
  [/guide$/i, "/guide"],
  [/edit inputs|edit (my )?answers/i, "/edit-inputs"],
  [/review (my )?inputs|back to inputs/i, "/review"],
  [/regenerate analysis first|retry analysis|remove cv & retry/i, "/analysis"],
  [/cancel input changes/i, "/profile"],
  [/end session/i, "/"],
]

function go(path: string) {
  if (window.location.pathname === path) {
    window.scrollTo({ top: 0, behavior: "smooth" })
    return
  }
  window.history.pushState({}, "", path)
  window.dispatchEvent(new PopStateEvent("popstate"))
  window.scrollTo({ top: 0, behavior: "smooth" })
}

function NotFound() {
  return (
    <main className="recovery">
      <img src="/assets/ad021.svg" alt="Beyond" />
      <p className="eyebrow">404 / PAGE NOT FOUND</p>
      <h1>This path is beyond this session.</h1>
      <p>The page may have moved, or the current session may have ended.</p>
      <button onClick={() => go("/")}>Return to the beginning ↗</button>
    </main>
  )
}

class ErrorBoundary extends Component<{ children: ReactNode; path: string }, {
  failed: boolean
}> {
  state = { failed: false }

  static getDerivedStateFromError() {
    return { failed: true }
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("Beyond interface error", error, info)
  }

  render() {
    if (this.state.failed) {
      return (
        <main className="error-state">
          <img src="/assets/d8774.svg" alt="Beyond" />
          <p className="section-kicker">A temporary detour</p>
          <h1>Something got in the way.</h1>
          <p>Please try again. Your next step is still here.</p>
          <button
            className="error-action"
            onClick={() => {
              this.setState({ failed: false })
              window.location.reload()
            }}
          >
            Try again
            <img src="/assets/54fe7.svg" alt="" />
          </button>
        </main>
      )
    }
    return this.props.children
  }
}

export default function App() {
  const [path, setPath] = React.useState(window.location.pathname)
  const currentPath = normalizePath(path)

  React.useEffect(() => {
    const update = () => setPath(window.location.pathname)
    window.addEventListener("popstate", update)
    return () => window.removeEventListener("popstate", update)
  }, [])

  const Screen = routes[currentPath]

  const handleClick = (event: React.MouseEvent) => {
    let target: HTMLElement | null = event.target as HTMLElement

    // Home link: When inside the application, clicking the Beyond wordmark returns home to the landing page
    const wordmark = target.closest('[data-name="Beyond wordmark"]')
    if (wordmark && currentPath !== "/") {
      event.preventDefault()
      go("/")
      return
    }

    // When on the landing page, let LandingPage handle its own in-page scrolling and CTA navigation
    if (currentPath === "/") {
      return
    }

    let match: typeof clickRoutes[number] | undefined

    // The approved Figma export uses styled divs and paragraphs for several
    // controls, so resolve the clicked label before checking its containers.
    for (let depth = 0; target && depth < 4; depth += 1) {
      const text = target.textContent?.trim() ?? ""
      match = clickRoutes.find(([pattern]) => pattern.test(text))
      if (match) break
      target = target.parentElement
    }

    if (match) {
      event.preventDefault()
      go(match[1])
    }
  }

  return (
    <ErrorBoundary path={currentPath}>
      <div onClick={handleClick}>
        {Screen ? <Screen onNavigate={go} /> : <NotFound />}
      </div>
    </ErrorBoundary>
  )
}
