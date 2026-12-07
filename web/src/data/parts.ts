/**
 * CONTRACT — the part registry. One entry per GLB in /public/parts (plus the two procedural
 * springs). Shared by the 3D engine (src/three) and the story/UI layer (src/story, src/ui).
 * Editorial copy about each part lives in src/content, keyed by PartId.
 */
export type GroupId =
  | 'case' | 'crystal' | 'caseback' | 'dial' | 'hands' | 'motion' | 'keyless'
  | 'plate' | 'power' | 'train' | 'escapement' | 'balance' | 'bridges'

export const GROUPS: GroupId[] = [
  'case', 'crystal', 'caseback', 'dial', 'hands', 'motion', 'keyless',
  'plate', 'power', 'train', 'escapement', 'balance', 'bridges',
]

/** How the engine moves a part. Arbor names are keys of movement.json `arbors`. */
export type Motion =
  | { type: 'static' }
  | { type: 'arbor'; arbor: string }          // rotates about movement Z at arbors[arbor].xy
  | { type: 'stem' }                           // rotates about the stem axis (y = 0, z = -2.6)
  | { type: 'hand'; arbor: string; hand: 'hour' | 'minute' | 'seconds' }
  | { type: 'procedural'; kind: 'mainspring' | 'hairspring' }

export interface PartDef {
  id: string
  /** file name in /parts without extension; null for procedural parts */
  file: string | null
  label: string
  group: GroupId
  motion: Motion
  /** mm along movement Z at explode = 1 (+ = towards the dial, - = towards the caseback) */
  lift: number
  /** mm along movement X at explode = 1 (the crown and stem pull out sideways) */
  slideX?: number
}

const s = (id: string, label: string, group: GroupId, lift: number, extra: Partial<PartDef> = {}): PartDef =>
  ({ id, file: id, label, group, motion: { type: 'static' }, lift, ...extra })
const a = (id: string, label: string, group: GroupId, arbor: string, lift: number): PartDef =>
  ({ id, file: id, label, group, motion: { type: 'arbor', arbor }, lift })

export const PARTS: PartDef[] = [
  // ---- outside
  s('crystal', 'Sapphire crystal', 'crystal', 34),
  s('bezel', 'Bezel', 'crystal', 29),
  s('case_middle', 'Case middle', 'case', 0),
  s('strap_top', 'Strap', 'case', 0),
  s('strap_bottom', 'Strap', 'case', 0),
  s('caseback', 'Caseback', 'caseback', -34),
  s('caseback_crystal', 'Display back', 'caseback', -38),
  // ---- dial side
  { id: 'hand_minute', file: 'hand_minute', label: 'Minute hand', group: 'hands', motion: { type: 'hand', arbor: 'center', hand: 'minute' }, lift: 24 },
  { id: 'hand_hour', file: 'hand_hour', label: 'Hour hand', group: 'hands', motion: { type: 'hand', arbor: 'center', hand: 'hour' }, lift: 21 },
  { id: 'hand_seconds', file: 'hand_seconds', label: 'Seconds hand', group: 'hands', motion: { type: 'hand', arbor: 'fourth', hand: 'seconds' }, lift: 20 },
  s('dial', 'Dial', 'dial', 15),
  a('hour_wheel', 'Hour wheel', 'motion', 'center', 10),
  a('minute_wheel', 'Minute wheel', 'motion', 'minute', 7),
  a('cannon_pinion', 'Cannon pinion', 'motion', 'center', 5),
  a('intermediate_setting_wheel', 'Intermediate setting wheel', 'keyless', 'intermediateSetting', 6),
  a('setting_wheel', 'Setting wheel', 'keyless', 'setting', 4),
  // ---- plate
  s('mainplate', 'Mainplate', 'plate', 0),
  s('jewels_plate', 'Plate jewels', 'plate', 0),
  s('banking_pins', 'Banking pins', 'escapement', 0),
  // ---- keyless works
  s('stem', 'Winding stem', 'keyless', 0, { motion: { type: 'stem' }, slideX: 10 }),
  s('crown', 'Crown', 'keyless', 0, { motion: { type: 'stem' }, slideX: 14 }),
  s('winding_pinion', 'Winding pinion', 'keyless', -3, { motion: { type: 'stem' }, slideX: 3 }),
  s('sliding_pinion', 'Sliding pinion', 'keyless', -3, { motion: { type: 'stem' } }),
  s('setting_lever', 'Setting lever', 'keyless', -5),
  s('yoke', 'Yoke', 'keyless', -6),
  s('yoke_spring', 'Yoke spring', 'keyless', -7),
  // ---- power
  a('barrel', 'Mainspring barrel', 'power', 'barrel', -5),
  { id: 'mainspring', file: null, label: 'Mainspring', group: 'power', motion: { type: 'procedural', kind: 'mainspring' }, lift: -8 },
  a('barrel_arbor', 'Barrel arbor', 'power', 'barrel', -8.5),
  a('barrel_lid', 'Barrel lid', 'power', 'barrel', -11),
  a('ratchet_wheel', 'Ratchet wheel', 'power', 'barrel', -23),
  a('crown_wheel', 'Crown wheel', 'power', 'crownWheel', -23),
  s('click', 'Click', 'power', -22),
  s('click_spring', 'Click spring', 'power', -22),
  // ---- going train
  a('center_wheel', 'Centre wheel', 'train', 'center', -12),
  a('third_wheel', 'Third wheel', 'train', 'third', -8),
  a('fourth_wheel', 'Fourth wheel', 'train', 'fourth', -10),
  // ---- escapement
  a('escape_wheel', 'Escape wheel', 'escapement', 'escape', -6),
  a('pallet_fork', 'Pallet fork', 'escapement', 'pallet', -4),
  s('pallet_bridge', 'Pallet bridge', 'escapement', -7.5),
  // ---- balance
  a('balance_wheel', 'Balance wheel', 'balance', 'balance', -11),
  { id: 'hairspring', file: null, label: 'Hairspring', group: 'balance', motion: { type: 'procedural', kind: 'hairspring' }, lift: -13.5 },
  s('balance_cock', 'Balance cock', 'balance', -17),
  // ---- bridges
  s('barrel_bridge', 'Barrel bridge', 'bridges', -17),
  s('train_bridge', 'Train bridge', 'bridges', -17),
  s('jewels_bridges', 'Bridge jewels', 'bridges', -19),
  s('screws_barrel_bridge', 'Bridge screws', 'bridges', -26),
  s('screws_train_bridge', 'Bridge screws', 'bridges', -26),
]

export const PART_BY_ID: Record<string, PartDef> = Object.fromEntries(PARTS.map((p) => [p.id, p]))
