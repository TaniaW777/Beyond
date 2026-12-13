/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** API origin when it isn't the page's own origin. Empty or unset: same
   * origin (the Vite dev proxy forwards /api, decision D4). Never a secret. */
  readonly VITE_API_BASE_URL?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
