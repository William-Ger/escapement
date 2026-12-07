/**
 * Editorial copy for every part of the calibre on this page, keyed by PartId: shown in explore
 * mode. Each calibre's copy lives in src/content/<calibre>/parts.ts.
 */
import { CALIBRE } from '@/calibre'
import { PARTS } from '@/data/parts'
import type { PartCopy, System } from './types'

export type { PartCopy, System } from './types'

/** Systems for the explore part list, in the order energy flows. */
export const SYSTEMS: System[] = CALIBRE.systems

export const PART_COPY: Record<string, PartCopy> = CALIBRE.copy

/** Display name for a part. */
export const partName = (id: string) => PART_COPY[id]?.name ?? PARTS.find((p) => p.id === id)?.label ?? id

if (import.meta.env.DEV) {
  const missing = PARTS.filter((p) => !PART_COPY[p.id]).map((p) => p.id)
  if (missing.length) console.warn('[content] parts without copy:', missing)
}
