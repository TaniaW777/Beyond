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
import { currentLocation, go } from "./navigation"
import { useSession } from "./session/SessionContext"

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

/** The "End session" control in the shared header (and the Guide). Matching
 * the element itself, not ancestors' text, means a click on a nearby label
 * such as "Current session only" never ends the session. */
function endSessionButton(target: HTMLElement): HTMLElement | null {
  const marked = target.closest<HTMLElement>('[data-action="end-session"]')
  if (marked) return marked
  const action = target.closest<HTMLElement>('[data-name="Action"]')
  return action && action.textContent?.trim() === "End session" ? action : null
}

/** R4 (spec §6.4): shown on every app screen after the session was lost. */
const SESSION_LOST_MESSAGE =
  "Your previous session is no longer available. It may have expired after an hour without " +
  "activity, or the service restarted. Your answers are still here. Please run your analysis again."

function SessionLostNotice() {
  const { state } = useSession()
  if (!state.sessionLost) return null
  return (
    <div
      className="bg-[#fff5d9] font-['Inter:Medium'] font-medium leading-[1.5] px-[80px] py-[12px] text-[#292925] text-[13px] w-full"
      data-name="Session lost"
      role="status"
    >
      {SESSION_LOST_MESSAGE}
    </div>
  )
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
  // the whole location is state, so a change of query string re-renders;
  // routes are still looked up by path only
  const [location, setLocation] = React.useState(currentLocation())
  const currentPath = normalizePath(location.split("?")[0])

  React.useEffect(() => {
    const update = () => setLocation(currentLocation())
    window.addEventListener("popstate", update)
    return () => window.removeEventListener("popstate", update)
  }, [])

  const Screen = routes[currentPath]
  const { endSession } = useSession()
  const ending = React.useRef(false)

  const handleClick = (event: React.MouseEvent) => {
    const target = event.target as HTMLElement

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

    // End session (spec §10, every screen): DELETE on the server (a 404 counts
    // as done), clear the state and sessionStorage, then return home
    if (endSessionButton(target)) {
      event.preventDefault()
      if (!ending.current) {
        ending.current = true
        void endSession().finally(() => {
          ending.current = false
          go("/")
        })
      }
      return
    }

    // R3: navigation only from explicit targets, never from matching text
    const nav = target.closest<HTMLElement>("[data-nav]")
    if (nav) {
      event.preventDefault()
      go(nav.dataset.nav!)
    }
  }

  // keyboard: Enter or Space on a data-nav or End session element
  const handleKeyDown = (event: React.KeyboardEvent) => {
    if (event.key !== "Enter" && event.key !== " ") return
    const el = event.target as HTMLElement
    if (el.matches("[data-nav], [data-action='end-session']")) {
      event.preventDefault()
      el.click()
    }
  }

  return (
    <ErrorBoundary path={currentPath}>
      <div onClick={handleClick} onKeyDown={handleKeyDown}>
        {currentPath !== "/" && <SessionLostNotice />}
        {Screen ? <Screen onNavigate={go} /> : <NotFound />}
      </div>
    </ErrorBoundary>
  )
}
