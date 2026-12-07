/**
 * The calibres this site can show. One `Calibre` = its movement spec, part registry, story
 * (chapters + poses), per-part copy and the few strings the shell prints. The page's calibre is
 * picked once from the URL path (./id.ts); every other module reads `CALIBRE`.
 *
 * Meta loading branches on `id` in src/three/meta.ts (G-02 adds spec/meta/g02/cage.json).
 */
import movementG01 from '@spec/movement.json'
import movementG02 from '@spec/movement.g02.json'
import type { PartDef } from '@/data/registry'
import { G01_PARTS } from '@/data/parts.g01'
import { G02_PARTS } from '@/data/parts.g02'
import type { Chapter, PartCopy, System } from '@/content/types'
import { G01_CHAPTERS } from '@/content/g01/chapters'
import { G01_COPY, G01_SYSTEMS } from '@/content/g01/parts'
import { G02_CHAPTERS } from '@/content/g02/chapters'
import { G02_COPY, G02_SYSTEMS } from '@/content/g02/parts'
import { CALIBRE_ID, CALIBRE_PATH, type CalibreId } from './id'

export { CALIBRE_ID, CALIBRE_PATH, type CalibreId }

export interface Calibre {
  id: CalibreId
  /** URL path of this calibre's page */
  path: string
  /** "Calibre G-01" */
  name: string
  /** "G-01" */
  code: string
  /** document title */
  title: string
  /** spec/movement*.json */
  movement: unknown
  parts: PartDef[]
  chapters: Chapter[]
  copy: Record<string, PartCopy>
  systems: System[]
  /** localStorage key for "has read to the end" (unlocks the header Explore button) */
  touredKey: string
  hero: {
    kicker: string
    title: string
    /** `{time}` is replaced by the live clock, `{when}` by "in the morning" etc. */
    line: string
    body: string
    facts: string[]
  }
  cta: { line: string; body: string }
  /** the quiet cross-link to the other calibre */
  other: { path: string; label: string; cta: string }
}

const G01: Calibre = {
  id: 'g01',
  path: CALIBRE_PATH.g01,
  name: 'Calibre G-01',
  code: 'G-01',
  title: 'How a Mechanical Watch Works: An Interactive 3D Explanation',
  movement: movementG01,
  parts: G01_PARTS,
  chapters: G01_CHAPTERS,
  copy: G01_COPY,
  systems: G01_SYSTEMS,
  touredKey: 'escapement:toured',
  hero: {
    kicker: 'A mechanical watch, explained',
    title: 'Escapement',
    line: 'It is {time} {when}. No battery was involved.',
    body: 'The watch on this page keeps your time with a coiled spring, a train of brass wheels and a balance swinging five beats a second. Scroll, and we will take it apart one plate at a time.',
    facts: ['Hand-wound', '17 jewels', '18,000 beats / h', '45 h reserve'],
  },
  cta: {
    line: 'Energy, held carefully and let go in equal pieces, is time.',
    body: 'Now take it apart yourself: turn it over, pull the layers away, slow the balance to a crawl or run a day in a minute.',
  },
  other: { path: CALIBRE_PATH.g02, label: 'Tourbillon', cta: 'The same movement with a tourbillon: Calibre G-02' },
}

const G02: Calibre = {
  id: 'g02',
  path: CALIBRE_PATH.g02,
  name: 'Calibre G-02',
  code: 'G-02',
  title: 'How a Tourbillon Works: An Interactive 3D Explanation',
  movement: movementG02,
  parts: G02_PARTS,
  chapters: G02_CHAPTERS,
  copy: G02_COPY,
  systems: G02_SYSTEMS,
  touredKey: 'escapement:toured:g02',
  hero: {
    kicker: 'A tourbillon, explained',
    title: 'Tourbillon',
    line: 'It is {time} {when}. Behind the display back, a small cage turns once a minute.',
    body: 'Calibre G-02 is the hand-wound movement from the first part of this site with one change: its balance, hairspring, pallet fork and escape wheel ride in a cage that carries them round once a minute. Scroll to see why, and how it is driven.',
    facts: ['Hand-wound', '19 jewels', '18,000 beats / h', 'Cage 1 turn / min'],
  },
  cta: {
    line: 'The regulator turns once a minute, and the watch keeps its time while it does.',
    body: 'Now take it apart yourself: turn it over, lift the cage out of the movement, slow the balance to a crawl or watch the cage turn at sixty times speed.',
  },
  other: { path: CALIBRE_PATH.g01, label: 'G-01', cta: 'The movement without a tourbillon: Calibre G-01' },
}

export const CALIBRES: Record<CalibreId, Calibre> = { g01: G01, g02: G02 }

/** The calibre on this page. */
export const CALIBRE: Calibre = CALIBRES[CALIBRE_ID]
