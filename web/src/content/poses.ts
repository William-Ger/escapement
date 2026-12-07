/**
 * Pose vocabulary for the story: named helpers that keep src/content/chapters.ts readable.
 * Everything here is pure data. Coordinates are movement millimetres (spec/SPEC.md).
 */
import { defaultPose, type CameraPose, type Pose } from '@/state/stage'
import { GROUPS, byId, type GroupId, type PartDef } from '@/data/registry'
import { G01_PARTS } from '@/data/parts.g01'
import M from '@spec/movement.json'
export { M }

// ---------------------------------------------------------------- conventions
/** Sign of `cam.shift[1]` that moves the watch UP the screen. The contract does not say;
 *  verified against the engine: positive = up (and shift is a fraction of the full viewport). */
export const SHIFT_UP = 1
/** Horizontal shift that parks the watch on the side away from the copy. */
export const SHIFT_X = 0.19

/** Copy on the left, watch parked right (and vice versa). */
export const WATCH_RIGHT: [number, number] = [SHIFT_X, 0]
export const WATCH_LEFT: [number, number] = [-SHIFT_X, 0]
export const WATCH_CENTRE: [number, number] = [0, 0]

// ---------------------------------------------------------------- spec numbers
export const ARBOR = M.arbors as unknown as Record<string, { xy: [number, number] }>
export const G = M.gears
export const xy = (arbor: string): [number, number] => ARBOR[arbor].xy

/** Rough resting position of each part (x, y, z) in movement mm, used to aim the camera.
 *  Rotating parts use their arbor; static parts use an eyeballed centroid. */
export const ANCHOR: Anchors = {
  crystal: [0, 0, 3.2], bezel: [0, 0, 3.0], case_middle: [0, 0, -1.3],
  strap_top: [0, 26, -1], strap_bottom: [0, -26, -1],
  caseback: [0, 0, -5.7], caseback_crystal: [0, 0, -5.7],
  hand_minute: [0, 0, 2.0], hand_hour: [0, 0, 1.7], hand_seconds: [...xy('fourth'), 1.6],
  dial: [0, 0, 1.2],
  hour_wheel: [0, 0, 0.6], minute_wheel: [...xy('minute'), 0.3], cannon_pinion: [0, 0, 0.3],
  intermediate_setting_wheel: [...xy('intermediateSetting'), 0.25], setting_wheel: [...xy('setting'), -0.8],
  mainplate: [0, 0, -0.5], jewels_plate: [0, -3, -0.5], banking_pins: [6.6, -7.4, -1.7],
  stem: [15, 0, -2.6], crown: [23.8, 0, -2.6], winding_pinion: [M.stem.windingPinionX, 0, -2.6],
  sliding_pinion: [15.5, 0, -2.6], setting_lever: [12.7, 1.8, -2], yoke: [14.4, 2.6, -2], yoke_spring: [11.5, 3.5, -2],
  barrel: [...xy('barrel'), -1.9], mainspring: [...xy('barrel'), -1.9], barrel_arbor: [...xy('barrel'), -2.6],
  barrel_lid: [...xy('barrel'), -2.7], ratchet_wheel: [...xy('barrel'), -4.2], crown_wheel: [...xy('crownWheel'), -4.2],
  click: [-6.4, 6.5, -4.1], click_spring: [-8, 6.9, -4.0],
  center_wheel: [0, 0, -3.0], third_wheel: [...xy('third'), -2.2], fourth_wheel: [...xy('fourth'), -2.6],
  escape_wheel: [...xy('escape'), -1.7], pallet_fork: [...xy('pallet'), -1.7], pallet_bridge: [6.6, -7.2, -2.1],
  balance_wheel: [...xy('balance'), -2.75], hairspring: [...xy('balance'), -3.3], balance_cock: [...xy('balance'), -3.75],
  barrel_bridge: [2, 6, -3.65], train_bridge: [-1, -6, -3.65], jewels_bridges: [0, -3, -3.65],
  screws_barrel_bridge: [2, 6, -4.0], screws_train_bridge: [-1, -6, -4.0],
}

export type Explode = Record<GroupId, number>

export type Anchors = Record<string, [number, number, number]>

/** Bind the aiming helpers to one calibre's registry and resting positions. */
export function makeAim(parts: Record<string, PartDef>, anchors: Anchors) {
  /** Where a part actually is once the pose's explode has been applied: aim cameras with this. */
  const aim = (id: string, explode: Partial<Explode> = {}, dz = 0): [number, number, number] => {
    const p = parts[id]
    const a = anchors[id] ?? [0, 0, 0]
    const e = explode[p.group] ?? 0
    return [a[0] + (p.slideX ?? 0) * e, a[1], a[2] + p.lift * e + dz]
  }
  /** Midpoint of several parts (after explode). */
  const aimBetween = (ids: string[], explode: Partial<Explode> = {}): [number, number, number] => {
    const pts = ids.map((i) => aim(i, explode))
    return [0, 1, 2].map((k) => pts.reduce((s, q) => s + q[k], 0) / pts.length) as [number, number, number]
  }
  return { aim, aimBetween }
}

/** G-01's aiming helpers. */
export const { aim, aimBetween } = makeAim(byId(G01_PARTS), ANCHOR)

/**
 * Slide a look-at point sideways on screen by `right` mm (negative = left) for a camera at
 * azimuth `az` on a watch with flip 0 or 1. Callouts radiate from the look-at point towards
 * their parts, so aiming a little to the copy side of the subject sends them away from the copy.
 */
export function nudge(t: [number, number, number], az: number, flip: number, right: number, dz = 0): [number, number, number] {
  const a = (az * Math.PI) / 180
  const sx = flip > 0.5 ? -1 : 1
  return [t[0] + sx * right * Math.cos(a), t[1] + right * Math.sin(a), t[2] + dz]
}

// ---------------------------------------------------------------- group presets
export const all = (v: number): Explode => Object.fromEntries(GROUPS.map((g) => [g, v])) as Explode
export const OUTSIDE: GroupId[] = ['case', 'crystal', 'caseback']
export const MOVEMENT: GroupId[] = ['motion', 'keyless', 'plate', 'power', 'train', 'escapement', 'balance', 'bridges']
export const DIAL_SIDE: GroupId[] = ['dial', 'hands']
export const set = (groups: GroupId[], v: number): Partial<Explode> => Object.fromEntries(groups.map((g) => [g, v]))
/** Show only these groups (others hidden). */
export const only = (groups: GroupId[], rest = 0): Explode => ({ ...all(rest), ...set(groups, 1) })
/** Hide the case, crystal and caseback, keep everything else. */
export const naked = (): Explode => ({ ...all(1), ...set(OUTSIDE, 0) })

// ---------------------------------------------------------------- editing
export interface PoseEdit {
  cam?: Partial<CameraPose>
  flip?: number
  spin?: number
  explode?: number | Partial<Explode>
  opacity?: Partial<Explode>
  focus?: string[]
  dim?: number
  timeScale?: number
  crownOut?: number
  crownTurn?: number
  wound?: number
  dof?: number
  labels?: Pose['labels']
  /** parts / groups taken out of the shot (persistent, like opacity: restate per chapter) */
  hide?: string[]
}

/**
 * Derive a pose from the previous one. Persistent fields (camera, flip, explode, opacity, hide,
 * timeScale, crownOut, wound, dof) carry over; per-beat fields (focus, dim, labels, crownTurn)
 * reset unless given, so stale callouts never leak into the next beat.
 */
export function edit(base: Pose, e: PoseEdit): Pose {
  const explode = typeof e.explode === 'number' ? all(e.explode) : { ...base.explode, ...(e.explode ?? {}) }
  return {
    cam: { ...base.cam, ...(e.cam ?? {}) },
    flip: e.flip ?? base.flip,
    spin: e.spin ?? base.spin,
    explode,
    opacity: { ...base.opacity, ...(e.opacity ?? {}) },
    focus: e.focus ?? [],
    dim: e.dim ?? (e.focus && e.focus.length ? 0.72 : 0),
    timeScale: Math.max(1e-3, e.timeScale ?? base.timeScale),
    crownOut: e.crownOut ?? base.crownOut,
    crownTurn: e.crownTurn ?? 0,
    wound: e.wound ?? base.wound,
    dof: e.dof ?? base.dof,
    labels: e.labels ?? [],
    hide: e.hide ?? base.hide ?? [],
  }
}

export const START: Pose = defaultPose()

// ---------------------------------------------------------------- live labels
/** Natural rotation periods in seconds of real time. */
export const PERIOD = {
  barrel: 3600 * (G.barrelTeeth.z / G.centerPinion.z),                          // 6.5 h
  center: 3600,
  third: 3600 / (G.centerWheel.z / G.thirdPinion.z),                            // 7.5 min
  fourth: 3600 / (G.centerWheel.z / G.thirdPinion.z) / (G.thirdWheel.z / G.fourthPinion.z), // 60 s
  escape: 0,
} as Record<string, number>
PERIOD.escape = PERIOD.fourth / (G.fourthWheel.z / G.escapePinion.z)           // 6 s

/** "1 turn / 6 h 30 min", "10 turns / s" … */
export function fmtPeriod(sec: number): string {
  if (sec >= 3600) {
    const h = Math.floor(sec / 3600), m = Math.round((sec % 3600) / 60)
    return m ? `1 turn / ${h} h ${m} min` : `1 turn / ${h} h`
  }
  if (sec >= 60) {
    const m = sec / 60
    return `1 turn / ${Number.isInteger(m) ? m : m.toFixed(1)} min`
  }
  if (sec >= 1.5) return `1 turn / ${sec < 10 ? sec.toFixed(1).replace(/\.0$/, '') : Math.round(sec)} s`
  const r = 1 / sec
  const n = r < 10 ? r.toFixed(1).replace(/\.0$/, '') : String(Math.round(r))
  return `${n} ${n === '1' ? 'turn' : 'turns'} / s`
}

/** Callouts for the going train that state the real speed and the speed on screen. */
export function trainLabels(ids: [string, string, string][]) {
  return (p: Pose): Pose['labels'] =>
    ids.map(([part, title, key]) => {
      const real = PERIOD[key]
      const shown = real / p.timeScale
      // e.g. "1 turn / 7.5 min · here 7.5 s"
      const here = fmtPeriod(shown).replace(/^1 turn \/ /, '')
      return { part, title, sub: Math.abs(p.timeScale - 1) < 0.05 ? fmtPeriod(real) : `${fmtPeriod(real)} · here ${here}` }
    })
}
