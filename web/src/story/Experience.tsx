/**
 * The story/UI layer root. Sits above the fixed WebGL canvas; transparent and click-through
 * everywhere except real controls, so the engine gets orbit/picking events in explore mode.
 */
import { useEffect, useRef } from 'react'
import { chapterForPath } from '@/content/routes'
import { AnimatePresence, motion, MotionConfig, useReducedMotion } from 'motion/react'
import { CHAPTERS, BEATS } from '@/content/chapters'
import { stage, useUI } from '@/state/stage'
import { Story } from './Story'
import { Rail } from './Rail'
import { Loader } from './Loader'
import { GitHubLink } from '@/ui/GitHubLink'
import { commit, enterExplore, scrollToBeat, scrollToChapter, useShell } from './shell'
import { lockScroll, startLenis, stopLenis } from './lenis'
import { useNarrow } from './useNarrow'
import { ExploreUI } from '@/ui/explore/ExploreUI'
import { revealPart } from '@/ui/explore/store'
import { TooltipProvider } from '@/ui/shadcn/tooltip'
import { cn } from '@/ui/lib/utils'
import '@/content/validate'
import { DebugWatch } from './DebugWatch'

const debugWatch = import.meta.env.DEV && new URLSearchParams(location.search).has('debugwatch')

function Scrim() {
  const chapter = useUI((s) => s.chapter)
  const mode = useUI((s) => s.mode)
  const narrow = useNarrow()
  const side = CHAPTERS[chapter]?.side ?? 'left'
  const show = mode === 'story'
  const strong = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (narrow) return
    let raf = 0
    const loop = () => {
      const d = stage.target.cam.dist
      const k = useUI.getState().mode === 'story' && useUI.getState().chapter > 0 ? Math.min(1, Math.max(0, (100 - d) / 45)) : 0
      if (strong.current) strong.current.style.opacity = k.toFixed(3)
      raf = requestAnimationFrame(loop)
    }
    raf = requestAnimationFrame(loop)
    return () => cancelAnimationFrame(raf)
  }, [narrow])
  return (
    <div aria-hidden className="pointer-events-none fixed inset-0 z-0">
      {narrow ? (
        <div className={cn('scrim-bottom absolute inset-x-0 bottom-0 h-[56svh] transition-opacity duration-700', show && chapter > 0 ? 'opacity-100' : chapter === 0 && show ? 'opacity-80' : 'opacity-0')} />
      ) : (
        <>
          <div className={cn('scrim-left absolute inset-0 transition-opacity duration-1000', show && side === 'left' ? 'opacity-100' : 'opacity-0')} />
          <div className={cn('scrim-right absolute inset-0 transition-opacity duration-1000', show && side === 'right' ? 'opacity-100' : 'opacity-0')} />
          {/* macro shots fill the screen with bright metal: deepen the scrim as the camera closes in */}
          <div ref={strong} className={cn('absolute inset-0 transition-[background] duration-1000', side === 'right' ? 'scrim-right-strong' : 'scrim-left-strong')} style={{ opacity: 0 }} />
        </>
      )}
    </div>
  )
}

function Masthead() {
  const toured = useShell((s) => s.toured)
  const mode = useUI((s) => s.mode)
  const chapter = useUI((s) => s.chapter)
  return (
    <AnimatePresence>
      {mode === 'story' && (
        <motion.header
          initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
          className="pointer-events-none fixed inset-x-0 top-0 z-30 flex items-start justify-between px-6 pt-5 max-md:top-11 max-md:px-4 max-md:pt-2 md:px-8"
        >
          <button
            type="button"
            onClick={() => scrollToChapter(0)}
            className={cn('pointer-events-auto smallcaps text-ivory-dim transition-opacity hover:text-ivory max-md:hidden', chapter === 0 && 'opacity-0')}
          >
            Escapement <span className="text-brass-dim">— Calibre G-01</span>
          </button>
          <div className="ml-auto flex items-center gap-2.5">
            <GitHubLink />
          {toured && (
              <button
                type="button"
                onClick={() => enterExplore()}
                className="pointer-events-auto border border-brass/60 px-3.5 py-2 font-mono text-[0.68rem] uppercase tracking-[0.16em] text-ivory transition-colors hover:bg-brass hover:text-ink max-md:px-2.5 max-md:py-1.5"
              >
                Explore
              </button>
            )}
          </div>
        </motion.header>
      )}
    </AnimatePresence>
  )
}

export function Experience() {
  const reduced = useReducedMotion() ?? false
  const ready = useShell((s) => s.ready)
  const mode = useUI((s) => s.mode)

  useEffect(() => {
    if ('scrollRestoration' in history) history.scrollRestoration = 'manual'
    startLenis(reduced)
    return () => stopLenis()
  }, [reduced])

  // hold the page still until the watch has loaded; then honour the chapter address, ?chapter / ?beat / ?explore
  useEffect(() => {
    if (!ready) { lockScroll(true); return }
    lockScroll(false)
    const q = new URLSearchParams(location.search)
    requestAnimationFrame(() => {
      const ch = q.get('chapter'), bt = q.get('beat')
      // a chapter address such as /mainspring opens the story at that chapter
      const pathId = chapterForPath(location.pathname)
      const pathChapter = pathId ? CHAPTERS.findIndex((c) => c.id === pathId) : -1
      if (bt != null) scrollToBeat(Math.min(BEATS.length - 1, Math.max(0, Number(bt) || 0)), true)
      else if (ch != null) scrollToChapter(Math.min(CHAPTERS.length - 1, Math.max(0, Number(ch) || 0)), true)
      else if (pathChapter >= 0) scrollToChapter(pathChapter, true)
      else window.scrollTo(0, 0)
      if (q.has('explore')) {
        enterExplore()
        const part = q.get('part')
        if (part) { revealPart(part); useUI.getState().select(part) }
      }
      commit()
    })
  }, [ready])

  return (
    <MotionConfig reducedMotion="user">
      <TooltipProvider delayDuration={300}>
        <div className="pointer-events-none relative z-10 text-ivory">
          {debugWatch && <DebugWatch />}
          <Scrim />
          <Story />
          {mode === 'story' && <Rail />}
          <Masthead />
          <AnimatePresence>{mode === 'explore' && <ExploreUI key="explore" />}</AnimatePresence>
          <Loader />
        </div>
      </TooltipProvider>
    </MotionConfig>
  )
}
