/**
 * Story-layer state that is not part of the engine contract, and the ONE writer of
 * `stage.target`. `commit()` branches on mode: in story mode it samples the scroll position,
 * in explore mode it builds the pose from the explore controls.
 */
import { create } from 'zustand'
import { stage, useUI } from '@/state/stage'
import { BEATS, CHAPTER_START, CHAPTERS } from '@/content/chapters'
import { sample, poseFor } from './timeline'
import { adaptPose, readingLine } from './adapt'
import { scrollToY, lockScroll } from './lenis'
import { explorePose } from '@/ui/explore/store'
import { CALIBRE } from '@/calibre'

const TOURED_KEY = CALIBRE.touredKey

interface Shell {
  ready: boolean
  toured: boolean
  setReady: () => void
  markToured: () => void
}

const readToured = () => { try { return localStorage.getItem(TOURED_KEY) === '1' } catch { return false } }

export const useShell = create<Shell>((set, get) => ({
  ready: false,
  toured: readToured(),
  setReady: () => set({ ready: true }),
  markToured: () => {
    if (get().toured) return
    try { localStorage.setItem(TOURED_KEY, '1') } catch { /* private mode */ }
    set({ toured: true })
  },
}))

/** Document-y centre of every beat block, measured by the Story component. */
export const metrics = { centres: [] as number[], nearest: 0 }

export function commit() {
  const ui = useUI.getState()
  if (ui.mode === 'explore') {
    stage.target = adaptPose(explorePose())
    return
  }
  const c = window.scrollY + window.innerHeight * readingLine()
  const s = sample(metrics.centres, c)
  const { pose, chapter } = poseFor(s)
  stage.target = adaptPose(pose)
  metrics.nearest = s.nearest
  if (chapter !== ui.chapter) ui.setChapter(chapter)
  if (chapter === CHAPTERS.length - 1) useShell.getState().markToured()
}

/** Scroll so that beat k sits on the reading line. */
export function scrollToBeat(k: number, immediate = false) {
  const c = metrics.centres[Math.max(0, Math.min(k, BEATS.length - 1))]
  if (c == null) return
  scrollToY(Math.max(0, c - window.innerHeight * readingLine()), immediate)
}

export const scrollToChapter = (i: number, immediate = false) =>
  scrollToBeat(i === 0 ? 0 : CHAPTER_START[i], immediate)

// ---------------------------------------------------------------- mode switching
let storyScrollY = 0

export function enterExplore() {
  storyScrollY = window.scrollY
  useShell.getState().markToured()
  useUI.getState().setMode('explore')
  lockScroll(true)
  commit()
}

/** Back to the story: to a chapter, or to where the reader left (the start if that was the end). */
export function exitExplore(chapter?: number) {
  useUI.getState().setMode('story')
  lockScroll(false)
  if (chapter != null) {
    scrollToChapter(chapter, true)
  } else {
    const atEnd = metrics.nearest >= BEATS.length - 1
    if (atEnd) scrollToChapter(0, true)
    else scrollToY(storyScrollY, true)
  }
  requestAnimationFrame(commit)
}
