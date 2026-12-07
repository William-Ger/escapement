/**
 * CONTRACT between the story/UI layer and the 3D engine.
 *
 *  - The story/UI layer WRITES `stage.target` (every frame while scrolling, or from the explore
 *    controls) and the discrete UI store.
 *  - The engine READS `stage.target` in its frame loop, damps towards it, and WRITES `telemetry`
 *    and the hover/selection callbacks. Nothing else crosses the boundary.
 *
 * Coordinates are movement millimetres (see spec/SPEC.md): +Z dial, -Z caseback, +X = 3 o'clock.
 */
import { create } from 'zustand'
import { GROUPS, type GroupId } from '@/data/registry'

export interface CameraPose {
  /** point looked at, movement mm (it follows the watch as it flips) */
  target: [number, number, number]
  /** degrees round the world up axis; 0 = looking from 6 o'clock towards 12 */
  az: number
  /** degrees above the horizon; 90 = straight down on to the watch */
  el: number
  /** mm from target to eye */
  dist: number
  fov: number
  /** where the look-at point lands on screen, as a fraction of the viewport from the centre:
   *  [0.2, 0] puts the watch right of centre to leave room for copy on the left */
  shift: [number, number]
}

export interface Pose {
  cam: CameraPose
  /** 0 = dial up, 1 = turned over, caseback up */
  flip: number
  /** degrees about the watch's own Z, applied before the flip */
  spin: number
  /** 0..1 per group; parts move by PartDef.lift * explode[group] */
  explode: Record<GroupId, number>
  /** 0..1 per group; 0 hides the group entirely */
  opacity: Record<GroupId, number>
  /** part ids to emphasise; everything else is dimmed by `dim` */
  focus: string[]
  /** 0..1 how strongly non-focused parts recede: up to ~0.75 they are desaturated and darkened;
   *  from 0.75 to 1 they also fade out, to nearly invisible at 1 */
  dim: number
  /** simulation seconds per real second: 1 = real time, 0.02 = slow motion, 600 = fast */
  timeScale: number
  /** 0 = crown pushed in (winding), 1 = pulled out (setting) */
  crownOut: number
  /** crown turning speed, rev/s. In winding position it winds the mainspring through the
   *  crown and ratchet wheels; in setting position it moves the hands. */
  crownTurn: number
  /** mainspring state of wind 0..1, or -1 to let the simulation own it */
  wound: number
  /** 0..1 depth-of-field strength */
  dof: number
  /** callouts drawn by the engine as leader lines anchored on parts; `at` (movement mm, in the
   *  part's own frame, so it follows the part's explode) pins the leader to a detail of the part */
  labels: { part: string; title: string; sub?: string; at?: [number, number, number] }[]
  /** part ids (or group ids) taken out of the shot outright: they fade to invisible quickly.
   *  Discrete, like `focus`: switches at the midpoint of a blend. */
  hide?: string[]
}

const all = (v: number) => Object.fromEntries(GROUPS.map((g) => [g, v])) as Record<GroupId, number>

export const defaultPose = (): Pose => ({
  cam: { target: [0, 0, 0], az: 0, el: 58, dist: 150, fov: 28, shift: [0, 0] },
  flip: 0, spin: 0,
  explode: all(0), opacity: all(1),
  focus: [], dim: 0, timeScale: 1, crownOut: 0, crownTurn: 0, wound: -1, dof: 0, labels: [], hide: [],
})

const lerp = (a: number, b: number, t: number) => a + (b - a) * t
const lerpAngle = (a: number, b: number, t: number) => a + ((((b - a) % 360) + 540) % 360 - 180) * t

/** Blend two poses. Continuous fields interpolate (timeScale in log space); the discrete ones
 *  (focus, labels) switch at the midpoint. */
export function lerpPose(a: Pose, b: Pose, t: number): Pose {
  const rec = (x: Record<GroupId, number>, y: Record<GroupId, number>) =>
    Object.fromEntries(GROUPS.map((g) => [g, lerp(x[g], y[g], t)])) as Record<GroupId, number>
  const d = t < 0.5 ? a : b
  return {
    cam: {
      target: [0, 1, 2].map((i) => lerp(a.cam.target[i], b.cam.target[i], t)) as [number, number, number],
      az: lerpAngle(a.cam.az, b.cam.az, t), el: lerp(a.cam.el, b.cam.el, t),
      dist: Math.exp(lerp(Math.log(a.cam.dist), Math.log(b.cam.dist), t)), fov: lerp(a.cam.fov, b.cam.fov, t),
      shift: [lerp(a.cam.shift[0], b.cam.shift[0], t), lerp(a.cam.shift[1], b.cam.shift[1], t)],
    },
    flip: lerp(a.flip, b.flip, t), spin: lerpAngle(a.spin, b.spin, t),
    explode: rec(a.explode, b.explode), opacity: rec(a.opacity, b.opacity),
    focus: d.focus, dim: lerp(a.dim, b.dim, t),
    timeScale: Math.exp(lerp(Math.log(Math.max(a.timeScale, 1e-4)), Math.log(Math.max(b.timeScale, 1e-4)), t)),
    crownOut: lerp(a.crownOut, b.crownOut, t), crownTurn: lerp(a.crownTurn, b.crownTurn, t),
    wound: a.wound < 0 || b.wound < 0 ? d.wound : lerp(a.wound, b.wound, t),
    dof: lerp(a.dof, b.dof, t), labels: d.labels, hide: d.hide ?? [],
  }
}

/** Mutable, read every frame, never triggers React renders. */
export const stage = { target: defaultPose() }

/** Written by the engine every frame for live read-outs in the UI. */
export const telemetry = {
  simTime: 0,            // simulation seconds since load
  beats: 0,              // escapement beats counted
  balanceDeg: 0,         // current balance angle
  wound: 0.8,            // mainspring state of wind 0..1
  loaded: 0,             // 0..1 asset loading progress
  fps: 60,
  /** wall-clock time shown by the hands, seconds since midnight */
  displaySeconds: 0,
}

export interface UIState {
  mode: 'story' | 'explore'
  chapter: number
  selected: string | null
  hovered: string | null
  setMode: (m: UIState['mode']) => void
  setChapter: (i: number) => void
  select: (id: string | null) => void
  hover: (id: string | null) => void
}

export const useUI = create<UIState>((set) => ({
  mode: 'story', chapter: 0, selected: null, hovered: null,
  setMode: (mode) => set({ mode, selected: null }),
  setChapter: (chapter) => set({ chapter }),
  select: (selected) => set({ selected }),
  hover: (hovered) => set({ hovered }),
}))
