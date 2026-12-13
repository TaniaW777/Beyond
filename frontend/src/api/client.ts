// Beyond API client (spec rev 118 §9.1): one request() built on fetch, an
// AbortController timeout, and every failure — HTTP error, network failure,
// timeout — turned into an ApiError. No retries happen here: whether a request
// may be repeated is decided by the caller (spec §9.4), because some requests
// create sessions or spend shared quota.

import type { ApiErrorBody, ApiErrorCode } from "./types"

/** Same-origin by default (the Vite dev proxy forwards /api to the backend,
 * decision D4); set VITE_API_BASE_URL only when the API lives elsewhere. */
export const API_BASE_URL: string = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/+$/, "")

export const DEFAULT_TIMEOUT_MS = 15_000

const NETWORK_MESSAGE = "We couldn't reach Beyond. Check your connection and try again."
const TIMEOUT_MESSAGE = "This is taking longer than expected. Please try again."
const GENERIC_MESSAGE = "Something went wrong. Please try again."

export class ApiError extends Error {
  readonly status: number
  readonly code: ApiErrorCode | string
  readonly retryable: boolean
  readonly detail: Record<string, unknown>
  /** Seconds from the Retry-After header, when the server sent one. */
  readonly retryAfterS: number | null

  constructor(init: {
    status: number
    code: ApiErrorCode | string
    message: string
    retryable: boolean
    detail?: Record<string, unknown>
    retryAfterS?: number | null
  }) {
    super(init.message)
    this.name = "ApiError"
    this.status = init.status
    this.code = init.code
    this.retryable = init.retryable
    this.detail = init.detail ?? {}
    this.retryAfterS = init.retryAfterS ?? null
  }
}

export function isApiError(e: unknown): e is ApiError {
  return e instanceof ApiError
}

export interface RequestOptions {
  json?: unknown
  timeoutMs?: number
  /** An outside signal (for example, a component unmounting) also aborts. */
  signal?: AbortSignal
}

/** Retry-After in seconds. The backend always sends whole seconds; an
 * HTTP-date is accepted too, for proxies that rewrite the header. */
export function parseRetryAfter(value: string | null, now: number = Date.now()): number | null {
  if (value == null || value.trim() === "") return null
  const trimmed = value.trim()
  if (/^\d+$/.test(trimmed)) return Number(trimmed)
  const at = Date.parse(trimmed)
  if (Number.isNaN(at)) return null
  return Math.max(0, Math.ceil((at - now) / 1000))
}

function isErrorBody(body: unknown): body is ApiErrorBody {
  if (typeof body !== "object" || body === null || !("error" in body)) return false
  const err = (body as { error: unknown }).error
  return typeof err === "object" && err !== null && typeof (err as { code?: unknown }).code === "string"
}

async function readJson(response: Response): Promise<unknown> {
  const text = await response.text()
  if (!text) return undefined
  try {
    return JSON.parse(text)
  } catch {
    return undefined
  }
}

export async function request<T>(method: string, path: string, options: RequestOptions = {}): Promise<T> {
  const controller = new AbortController()
  let timedOut = false
  const timer = setTimeout(() => {
    timedOut = true
    controller.abort()
  }, options.timeoutMs ?? DEFAULT_TIMEOUT_MS)
  const onOuterAbort = () => controller.abort()
  if (options.signal?.aborted) {
    clearTimeout(timer)
    controller.abort()
  } else {
    options.signal?.addEventListener("abort", onOuterAbort)
  }

  const init: RequestInit = { method, signal: controller.signal, headers: {} }
  if (options.json !== undefined) {
    init.body = JSON.stringify(options.json)
    ;(init.headers as Record<string, string>)["Content-Type"] = "application/json"
  }

  let response: Response
  try {
    response = await fetch(`${API_BASE_URL}${path}`, init)
  } catch (e) {
    if (timedOut) {
      throw new ApiError({ status: 0, code: "timeout", message: TIMEOUT_MESSAGE, retryable: true })
    }
    if (options.signal?.aborted) throw e // the caller cancelled; not an API failure
    throw new ApiError({ status: 0, code: "network", message: NETWORK_MESSAGE, retryable: true })
  } finally {
    clearTimeout(timer)
    options.signal?.removeEventListener("abort", onOuterAbort)
  }

  const body = await readJson(response)
  if (response.ok) return body as T

  const retryAfterS = parseRetryAfter(response.headers.get("Retry-After"))
  if (isErrorBody(body)) {
    const { code, message, retryable, detail } = body.error
    throw new ApiError({
      status: response.status,
      code,
      message: message || GENERIC_MESSAGE,
      retryable: Boolean(retryable),
      detail: detail ?? {},
      retryAfterS,
    })
  }
  // not Beyond's envelope (for example, a proxy's HTML error page)
  throw new ApiError({
    status: response.status,
    code: "http_error",
    message: GENERIC_MESSAGE,
    retryable: response.status >= 500 || response.status === 429,
    retryAfterS,
  })
}
