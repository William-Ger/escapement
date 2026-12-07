/**
 * Calibre G-02's part registry (spec/G02.md): the G-01 list without the plate-fixed balance cock,
 * pallet bridge and banking pins, plus the tourbillon (cage, fixed wheel, bridge, cage jewels and
 * screws). Re-made parts load from /parts/g02/ and fall back to the G-01 file until it exists.
 *
 * Exploded, the tourbillon separates along Z (towards the caseback): plate 0, fixed wheel,
 * escape wheel and fork, balance and hairspring, cage, bridge.
 */
import { G01_PARTS } from './parts.g01'
import { s, type PartDef } from './registry'

const REMOVED = new Set(['balance_cock', 'pallet_bridge', 'banking_pins'])
/** ids re-made for G-02 (loaded from g02/ when present, else the G-01 file) */
const REMADE = new Set([
  'fourth_wheel', 'escape_wheel', 'pallet_fork', 'balance_wheel', 'mainplate', 'jewels_plate', 'train_bridge',
  'jewels_bridges', 'screws_train_bridge', 'barrel_bridge', 'dial', 'caseback',
  // skeleton revision: open-worked hands (the barrel and its lid stay G-01's, solid)
  'hand_hour', 'hand_minute',
])

/** z mapping for the G-01 escapement files standing in for the scaled in-cage parts (movement.json → G02.md) */
const SCALED: Record<string, { from: number; to: number }> = {
  escape_wheel: { from: -1.7, to: -1.75 },   // escape wheel plane
  pallet_fork: { from: -1.7, to: -1.75 },    // pallet plane
  balance_wheel: { from: -2.75, to: -2.38 }, // balance rim mid
}

/** in-cage parts: frame, arbor (cage frame) and lift */
const IN_CAGE: Record<string, { arbor: 'escape' | 'pallet' | 'balance'; lift: number }> = {
  escape_wheel: { arbor: 'escape', lift: -8.5 },
  pallet_fork: { arbor: 'pallet', lift: -8.5 },
  balance_wheel: { arbor: 'balance', lift: -11 },
  hairspring: { arbor: 'balance', lift: -12.5 },
}

const fromG01 = (p: PartDef): PartDef => {
  let d: PartDef = { ...p }
  if (REMADE.has(p.id)) d = { ...d, file: `g02/${p.id}`, fallbackFile: p.file ?? undefined }
  const c = IN_CAGE[p.id]
  if (c) {
    d.frame = 'cage-arbor'
    d.lift = c.lift
    if (d.motion.type === 'arbor') d.motion = { type: 'arbor', arbor: c.arbor }
    if (SCALED[p.id]) d.fallbackScale = { s: 0.6, ...SCALED[p.id] }
  }
  return d
}

const g = (id: string, label: string, lift: number, extra: Partial<PartDef> = {}): PartDef =>
  s(id, label, 'tourbillon', lift, { file: `g02/${id}`, ...extra })

const TOURBILLON: PartDef[] = [
  // screwed to the plate, coaxial with the cage; it never turns (authored in movement coordinates)
  g('fixed_wheel', 'Fixed wheel', -2.5),
  g('tourbillon_cage', 'Tourbillon cage', -17, { frame: 'cage' }),
  g('jewels_cage', 'Cage jewels', -17, { frame: 'cage' }),
  g('screws_cage', 'Cage screws', -17, { frame: 'cage' }),
  g('tourbillon_bridge', 'Tourbillon bridge', -24),
]

export const G02_PARTS: PartDef[] = [
  ...G01_PARTS.filter((p) => !REMOVED.has(p.id)).map(fromG01),
  ...TOURBILLON,
]
