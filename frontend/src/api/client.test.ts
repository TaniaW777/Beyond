import { describe, expect, it, vi } from "vitest"

import { ApiError, isApiError, parseRetryAfter, request } from "./client"
import busy from "../test/fixtures/api/error_busy.json"
import rateLimited from "../test/fixtures/api/error_rate_limited.json"
import notFound from "../test/fixtures/api/error_session_not_found.json"
import stale from "../test/fixtures/api/error_stale_generation.json"
import validation from "../test/fixtures/api/error_validation.json"

function respond(status: number, body: unknown, headers: Record<string, string> = {}) {
  // a 204 response must have a null body
  const text = typeof body === "string" ? body : body === undefined ? null : JSON.stringify(body)
  return vi.fn(async (_url?: string, _init?: RequestInit) => new Response(text, { status, headers }))
}

async function failure(p: Promise<unknown>): Promise<ApiError> {
  try {
    await p
  } catch (e) {
    expect(isApiError(e)).toBe(true)
    return e as ApiError
  }
  throw new Error("expected the request to fail")
}

describe("request: success", () => {
  it("returns parsed JSON for 200 and 201", async () => {
    vi.stubGlobal("fetch", respond(201, { session_id: "s", generation: 0 }))
    expect(await request("POST", "/api/session")).toEqual({ session_id: "s", generation: 0 })
  })

  it("returns undefined for an empty body", async () => {
    vi.stubGlobal("fetch", respond(204, undefined))
    expect(await request("DELETE", "/api/x")).toBeUndefined()
  })

  it("sends JSON with a content type, and no body otherwise", async () => {
    const fetchMock = respond(200, {})
    vi.stubGlobal("fetch", fetchMock)
    await request("POST", "/api/discover", { json: { session_id: "s" } })
    const [url, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit]
    expect(url).toBe("/api/discover")                       // same origin by default
    expect(init.method).toBe("POST")
    expect(init.body).toBe('{"session_id":"s"}')
    expect((init.headers as Record<string, string>)["Content-Type"]).toBe("application/json")
    await request("GET", "/api/status")
    const [, getInit] = fetchMock.mock.calls[1] as unknown as [string, RequestInit]
    expect(getInit.body).toBeUndefined()
  })
})

describe("request: Beyond's error envelope (spec §8.1)", () => {
  it.each([
    ["busy", busy, 429, { "Retry-After": "15" }, true, 15],
    ["rate_limited", rateLimited, 429, { "Retry-After": "3600" }, true, 3600],
    ["session_not_found", notFound, 404, {}, false, null],
    ["stale_generation", stale, 409, {}, false, null],
    ["validation_error", validation, 422, {}, false, null],
  ])("%s", async (code, body, status, headers, retryable, retryAfter) => {
    vi.stubGlobal("fetch", respond(status, body, headers))
    const err = await failure(request("POST", "/api/x"))
    expect(err.status).toBe(status)
    expect(err.code).toBe(code)
    expect(err.retryable).toBe(retryable)
    expect(err.retryAfterS).toBe(retryAfter)
    expect(err.message).toBe((body as { error: { message: string } }).error.message)
    expect(err.detail).toEqual((body as { error: { detail: unknown } }).error.detail)
  })

  it("keeps detail fields such as current_generation", async () => {
    vi.stubGlobal("fetch", respond(409, stale))
    const err = await failure(request("POST", "/api/discover"))
    expect(err.detail.current_generation).toBe(2)
  })
})

describe("request: failures without an envelope", () => {
  it("network failure -> code network, retryable", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => { throw new TypeError("Failed to fetch") }))
    const err = await failure(request("GET", "/api/status"))
    expect(err).toMatchObject({ status: 0, code: "network", retryable: true })
    expect(err.message).toMatch(/couldn't reach Beyond/)
  })

  it("timeout -> code timeout, and the request is aborted", async () => {
    vi.useFakeTimers()
    let signal: AbortSignal | undefined
    vi.stubGlobal("fetch", vi.fn((_url: string, init: RequestInit) => {
      signal = init.signal ?? undefined
      return new Promise((_resolve, reject) => {
        init.signal?.addEventListener("abort", () => reject(new DOMException("aborted", "AbortError")))
      })
    }))
    const pending = failure(request("POST", "/api/discover", { timeoutMs: 5_000 }))
    await vi.advanceTimersByTimeAsync(5_000)
    const err = await pending
    expect(err).toMatchObject({ status: 0, code: "timeout", retryable: true })
    expect(signal?.aborted).toBe(true)
  })

  it("a proxy's HTML error page -> http_error, retryable for 5xx", async () => {
    vi.stubGlobal("fetch", respond(502, "<html>Bad gateway</html>", { "Retry-After": "7" }))
    const err = await failure(request("GET", "/api/status"))
    expect(err).toMatchObject({ status: 502, code: "http_error", retryable: true, retryAfterS: 7 })
    vi.stubGlobal("fetch", respond(403, "Forbidden"))
    expect(await failure(request("GET", "/api/status"))).toMatchObject({ code: "http_error", retryable: false })
  })

  it("an outside abort is re-thrown, not reported as an API failure", async () => {
    const outer = new AbortController()
    vi.stubGlobal("fetch", vi.fn((_url: string, init: RequestInit) => new Promise((_r, reject) => {
      init.signal?.addEventListener("abort", () => reject(new DOMException("aborted", "AbortError")))
    })))
    const pending = request("GET", "/api/status", { signal: outer.signal })
    outer.abort()
    await expect(pending).rejects.toBeInstanceOf(DOMException)
  })

  it("an already-aborted outer signal aborts immediately without triggering timeout", async () => {
    const outer = new AbortController()
    outer.abort()
    let seenAborted = false
    vi.stubGlobal("fetch", vi.fn((_url: string, init: RequestInit) => {
      seenAborted = Boolean(init.signal?.aborted)
      return Promise.reject(new DOMException("aborted", "AbortError"))
    }))
    await expect(request("GET", "/api/status", { signal: outer.signal })).rejects.toBeInstanceOf(DOMException)
    expect(seenAborted).toBe(true)
  })

  it("slow Groq profile and chat calls (>90s, <195s) complete cleanly instead of timing out prematurely", async () => {
    vi.useFakeTimers()
    const { submitProfile, advisorChat, TIMEOUTS_MS } = await import("./endpoints")
    vi.stubGlobal("fetch", vi.fn((_url: string, init: RequestInit) => new Promise<Response>((resolve, reject) => {
      const done = setTimeout(() => {
        resolve(new Response(JSON.stringify({ ok: true }), { status: 200 }))
      }, 150_000)
      init.signal?.addEventListener("abort", () => {
        clearTimeout(done)
        reject(new DOMException("aborted", "AbortError"))
      })
    })))

    const pReq = submitProfile({ immediate_priority: "Find ML internships" })
    await vi.advanceTimersByTimeAsync(150_000)
    await expect(pReq).resolves.toEqual({ ok: true })

    const cReq = advisorChat("s1", 1, "Which first?")
    await vi.advanceTimersByTimeAsync(150_000)
    await expect(cReq).resolves.toEqual({ ok: true })

    // Above 195s, client aborts with retryable timeout error
    vi.stubGlobal("fetch", vi.fn((_url: string, init: RequestInit) => new Promise<Response>((_r, reject) => {
      init.signal?.addEventListener("abort", () => reject(new DOMException("aborted", "AbortError")))
    })))
    const slowReq = failure(advisorChat("s1", 1, "Still working?"))
    await vi.advanceTimersByTimeAsync(TIMEOUTS_MS.chat)
    const err = await slowReq
    expect(err).toMatchObject({ status: 0, code: "timeout", retryable: true })
  })
})

describe("parseRetryAfter", () => {
  it("reads seconds and HTTP dates", () => {
    expect(parseRetryAfter("30")).toBe(30)
    expect(parseRetryAfter(" 0 ")).toBe(0)
    expect(parseRetryAfter(null)).toBeNull()
    expect(parseRetryAfter("")).toBeNull()
    expect(parseRetryAfter("soon")).toBeNull()
    const now = Date.parse("2026-01-01T00:00:00Z")
    expect(parseRetryAfter("Thu, 01 Jan 2026 00:00:42 GMT", now)).toBe(42)
    expect(parseRetryAfter("Wed, 31 Dec 2025 23:00:00 GMT", now)).toBe(0)
  })
})

describe("API base URL", () => {
  it("prefixes requests when VITE_API_BASE_URL is set, without a trailing slash", async () => {
    vi.stubEnv("VITE_API_BASE_URL", "https://api.example.org/")
    vi.resetModules()
    const fresh = await import("./client")
    const fetchMock = respond(200, {})
    vi.stubGlobal("fetch", fetchMock)
    await fresh.request("GET", "/api/status")
    expect((fetchMock.mock.calls[0] as unknown as [string])[0]).toBe("https://api.example.org/api/status")
  })
})
