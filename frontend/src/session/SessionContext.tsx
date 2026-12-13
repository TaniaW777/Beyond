// SessionProvider and useSession() (spec rev 118 §9.1–9.2).
//
// The state lives in a small synchronous store (not useReducer) so the
// pipeline can read the result of an action immediately after dispatching it.
// Components subscribe through useSyncExternalStore. The session ID, the
// generation and the drafts are mirrored to sessionStorage (key beyond.v1,
// §6.4); on load, a stored session is restored with GETs only.

import React, { createContext, useContext, useEffect, useMemo, useSyncExternalStore } from "react"

import * as endpoints from "../api/endpoints"
import { createPipeline, type Api, type Pipeline } from "./pipeline"
import {
  type Action,
  type SessionState,
  clearStored,
  initialState,
  loadStored,
  reducer,
  saveStored,
} from "./state"

export interface SessionStore {
  getState: () => SessionState
  dispatch: (action: Action) => void
  subscribe: (listener: () => void) => () => void
}

export function createSessionStore(initial: SessionState): SessionStore {
  let state = initial
  const listeners = new Set<() => void>()
  return {
    getState: () => state,
    dispatch(action) {
      const next = reducer(state, action)
      if (next === state) return
      state = next
      for (const l of listeners) l()
    },
    subscribe(listener) {
      listeners.add(listener)
      return () => listeners.delete(listener)
    },
  }
}

interface SessionContextValue {
  store: SessionStore
  pipeline: Pipeline
  /** End session: DELETE on the server, forget everything here (spec §10). */
  endSession: () => Promise<void>
}

const SessionContext = createContext<SessionContextValue | null>(null)

export function SessionProvider({ children, api = endpoints, storage }: {
  children: React.ReactNode
  /** Injected in tests. */
  api?: Api
  storage?: Storage
}) {
  const value = useMemo<SessionContextValue>(() => {
    const stored = loadStored(storage)
    const store = createSessionStore(initialState(stored ? {
      sessionId: stored.session_id, generation: stored.generation,
      draft: stored.draft, submitted: stored.submitted, run: stored.run,
    } : undefined))
    const pipeline = createPipeline({ api, getState: store.getState, dispatch: store.dispatch })
    store.subscribe(() => saveStored(store.getState(), storage))
    return {
      store,
      pipeline,
      async endSession() {
        await pipeline.endSession()
        clearStored(storage)
      },
    }
    // the provider is created once per page load
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    if (value.store.getState().restoring) void value.pipeline.restore()
  }, [value])

  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>
}

function useCtx(): SessionContextValue {
  const ctx = useContext(SessionContext)
  if (!ctx) throw new Error("useSession must be used inside <SessionProvider>")
  return ctx
}

/** The current state plus the actions screens use. */
export function useSession() {
  const { store, pipeline, endSession } = useCtx()
  const state = useSyncExternalStore(store.subscribe, store.getState, store.getState)
  return { state, dispatch: store.dispatch, pipeline, endSession }
}
