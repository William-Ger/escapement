/**
 * Part-registry types and the group list. A leaf of the import graph (only the calibre id), so
 * state/stage.ts and every calibre's content can use it without cycles.
 */
import { CALIBRE_ID } from '@/calibre/id'

export type GroupId =
  | 'case' | 'crystal' | 'caseback' | 'dial' | 'hands' | 'motion' | 'keyless'
  | 'plate' | 'power' | 'train' | 'escapement' | 'balance' | 'bridges' | 'tourbillon'

const G01_GROUPS: GroupId[] = [
  'case', 'crystal', 'caseback', 'dial', 'hands', 'motion', 'keyless',
  'plate', 'power', 'train', 'escapement', 'balance', 'bridges',
]
const G02_GROUPS: GroupId[] = [...G01_GROUPS, 'tourbillon']

/** The groups of the calibre on this page. G-01 keeps exactly its thirteen. */
export const GROUPS: GroupId[] = CALIBRE_ID === 'g02' ? G02_GROUPS : G01_GROUPS

/** How the engine moves a part. Arbor names are keys of movement.json `arbors`. */
export type Motion =
  | { type: 'static' }
  | { type: 'arbor'; arbor: string }          // rotates about movement Z at arbors[arbor].xy
  | { type: 'stem' }                           // rotates about the stem axis (y = 0, z = -2.6)
  | { type: 'hand'; arbor: string; hand: 'hour' | 'minute' | 'seconds' }
  | { type: 'procedural'; kind: 'mainspring' | 'hairspring' }

/**
 * Which frame a part lives in (G-02):
 *  - 'movement'    the plate frame (every G-01 part)
 *  - 'cage'        fixed to the tourbillon cage: carried round the cage axis by θc, authored in the
 *                  cage frame (origin on the cage axis)
 *  - 'cage-arbor'  turns about its own arbor (escape | pallet | balance), whose position is in the
 *                  cage frame and is carried round by the cage
 */
export type Frame = 'movement' | 'cage' | 'cage-arbor'

export interface PartDef {
  id: string
  /** file name in /parts without extension (may be in a sub-folder, e.g. `g02/fourth_wheel`); null for procedural parts */
  file: string | null
  /** loaded instead when `file` is not in the parts index (G-02 parts that fall back to the G-01 file) */
  fallbackFile?: string
  /** a G-01 escapement file standing in for a G-02 in-cage part: scale xy by `s` about the axis and
   *  z by `s` about `from`, moved to `to` (movement mm) */
  fallbackScale?: { s: number; from: number; to: number }
  label: string
  group: GroupId
  motion: Motion
  /** default frame; spec/meta/g02/cage.json `parts` may override it */
  frame?: Frame
  /** mm along movement Z at explode = 1 (+ = towards the dial, - = towards the caseback) */
  lift: number
  /** mm along movement X at explode = 1 (the crown and stem pull out sideways) */
  slideX?: number
}

export const s = (id: string, label: string, group: GroupId, lift: number, extra: Partial<PartDef> = {}): PartDef =>
  ({ id, file: id, label, group, motion: { type: 'static' }, lift, ...extra })
export const a = (id: string, label: string, group: GroupId, arbor: string, lift: number): PartDef =>
  ({ id, file: id, label, group, motion: { type: 'arbor', arbor }, lift })

export const byId = (parts: PartDef[]): Record<string, PartDef> => Object.fromEntries(parts.map((p) => [p.id, p]))
