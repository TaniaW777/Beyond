// In-app navigation (spec rev 118 §9.3). The router in App.tsx listens to
// popstate; the location includes the query string, so routes such as
// /opportunity?id=c3&g=7 work.

/** The current location: pathname plus query string (spec §9.3). */
export function currentLocation(): string {
  return window.location.pathname + window.location.search
}

/** Navigate inside the app. `path` may carry a query string, for example
 * "/opportunity?id=c3&g=7"; going to the current location only scrolls up. */
export function go(path: string) {
  if (currentLocation() === path) {
    window.scrollTo({ top: 0, behavior: "smooth" })
    return
  }
  window.history.pushState({}, "", path)
  window.dispatchEvent(new PopStateEvent("popstate"))
  window.scrollTo({ top: 0, behavior: "smooth" })
}
