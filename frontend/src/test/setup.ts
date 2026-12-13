import { cleanup } from "@testing-library/react"
import { afterEach, vi } from "vitest"

// Each test starts with a clean DOM, real timers and no leftover stubs.
afterEach(() => {
  cleanup()
  vi.useRealTimers()
  vi.unstubAllGlobals()
  vi.unstubAllEnvs()
  window.sessionStorage.clear()
})
