/**
 * Which calibre this page shows, read once from the URL path at startup. A leaf module (no
 * imports) so the registry, the engine and the content can all branch on it without cycles.
 * Moving between calibres is a full page load (the loader and sim are module-level singletons).
 *
 *   /            Calibre G-01 (default)
 *   /tourbillon  Calibre G-02, the tourbillon
 */
export type CalibreId = 'g01' | 'g02'

export const CALIBRE_PATH: Record<CalibreId, string> = { g01: '/', g02: '/tourbillon' }

export function calibreFromPath(pathname: string): CalibreId {
  const p = pathname.replace(/\/+$/, '') || '/'
  return p === CALIBRE_PATH.g02 ? 'g02' : 'g01'
}

export const CALIBRE_ID: CalibreId = typeof window !== 'undefined' ? calibreFromPath(window.location.pathname) : 'g01'
