/**
 * Pure scroll → pose mapping. Beats are anchored on the page by the vertical centre of their
 * copy block; the "reading line" is a fixed fraction of the viewport. While a beat's centre is
 * near the reading line the watch holds that beat's pose; between two beats it eases across.
 */
import { lerpPose, type Pose } from '@/state/stage'
import { BEATS } from '@/content/chapters'

/** fraction of each beat-to-beat span spent holding at either end */
export const HOLD = 0.2

const easeInOut = (u: number) => (u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2)
const clamp01 = (x: number) => Math.min(1, Math.max(0, x))

export interface Sample {
  /** index of the beat we are leaving */
  k: number
  /** eased mix towards beat k + 1 */
  t: number
  /** the beat whose copy is nearest the reading line */
  nearest: number
}

/** `c` = document y of the reading line; `centres` = document y of each beat's centre. */
export function sample(centres: number[], c: number): Sample {
  const n = centres.length
  if (!n || c <= centres[0]) return { k: 0, t: 0, nearest: 0 }
  if (c >= centres[n - 1]) return { k: n - 1, t: 0, nearest: n - 1 }
  let k = 0
  while (k < n - 2 && c >= centres[k + 1]) k++
  const raw = (c - centres[k]) / Math.max(1, centres[k + 1] - centres[k])
  const t = easeInOut(clamp01((raw - HOLD) / (1 - 2 * HOLD)))
  return { k, t, nearest: raw < 0.5 ? k : k + 1 }
}

let lastKey = ''
let lastLabels: Pose['labels'] = []

/** Blend the poses of the sample; live labels are rebuilt only when their text changes. */
export function poseFor(s: Sample): { pose: Pose; chapter: number } {
  const a = BEATS[s.k]
  const b = BEATS[Math.min(s.k + 1, BEATS.length - 1)]
  const pose = s.t <= 0 ? { ...a.pose } : s.t >= 1 ? { ...b.pose } : lerpPose(a.pose, b.pose, s.t)
  const owner = s.t < 0.5 ? a : b
  if (owner.live) {
    const labels = owner.live(pose)
    const key = JSON.stringify(labels)
    if (key !== lastKey) { lastKey = key; lastLabels = labels }
    pose.labels = lastLabels
  }
  return { pose, chapter: BEATS[s.nearest].chapter }
}
