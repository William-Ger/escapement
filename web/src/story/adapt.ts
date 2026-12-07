/**
 * The one place that adapts authored (wide-screen) poses to the viewport.
 * Wide: watch parked beside the copy via cam.shift. Narrow: watch in the upper half, copy in
 * a bottom sheet, camera pulled back so the watch still fits the width.
 */
import type { Pose } from '@/state/stage'
import { SHIFT_UP } from '@/content/poses'

export const isNarrow = (w = window.innerWidth, h = window.innerHeight) => w < 768 || w / h < 0.85

/** Where the reading line sits, as a fraction of the viewport height. */
export const readingLine = () => (isNarrow() ? 0.7 : 0.5)

export function adaptPose(p: Pose, w = window.innerWidth, h = window.innerHeight): Pose {
  if (!isNarrow(w, h)) {
    // very wide screens: keep the watch from drifting too far from the copy
    const k = Math.min(1, 1.78 / (w / h))
    return k === 1 ? p : { ...p, cam: { ...p.cam, shift: [p.cam.shift[0] * Math.max(0.8, k), p.cam.shift[1]] } }
  }
  const aspect = w / h
  // authored framing assumes ~60% of a 16:10 width for the watch; match that width here
  const pull = Math.min(2.6, Math.max(1, 1.04 / aspect))
  return {
    ...p,
    // wide poses aim a little to the copy side of the subject (so callouts radiate away from the
    // copy); with the copy below, give that back so the subject sits in the middle
    cam: { ...p.cam, dist: p.cam.dist * pull, shift: [p.cam.dist < 100 ? Math.sign(p.cam.shift[0]) * -0.07 : 0, 0.255 * SHIFT_UP] },
  }
}
