/**
 * Explore mode: scroll is locked, the engine orbits and picks, and these controls write the
 * rest of the Pose through the shared `commit()`.
 */
import { CalibreLink, GitHubLink } from '@/ui/GitHubLink'
import { CALIBRE } from '@/calibre'
import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { motion } from 'motion/react'
import { ArrowLeft, List } from 'lucide-react'
import { useUI } from '@/state/stage'
import { commit, exitExplore } from '@/story/shell'
import { useNarrow } from '@/story/useNarrow'
import { useExplore } from './store'
import { ORDER, PartCard, PartList, selectPart } from './PartPanels'
import { CrownButton, ExplodeControl, FlipButton, LayersControl, Readouts, ResetButton, SpeedControl, WindButton } from './Controls'

const isTyping = (t: EventTarget | null) =>
  t instanceof HTMLElement && !!t.closest('[role="slider"], input, textarea, select, [contenteditable="true"]')

function useExploreKeys() {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.metaKey || e.ctrlKey || e.altKey || isTyping(e.target)) return
      // an open popover owns Escape and the arrows
      if (document.querySelector('[data-slot="popover-content"]')) return
      const { selected } = useUI.getState()
      if (e.key === 'ArrowDown' || e.key === 'ArrowRight' || e.key === 'ArrowUp' || e.key === 'ArrowLeft') {
        e.preventDefault()
        const dir = e.key === 'ArrowDown' || e.key === 'ArrowRight' ? 1 : -1
        const i = selected ? ORDER.indexOf(selected) : dir > 0 ? -1 : 0
        selectPart(ORDER[(i + dir + ORDER.length) % ORDER.length])
      } else if (e.key === 'Escape') {
        if (selected) selectPart(null)
      } else if (e.key === 'f' || e.key === 'F') {
        useExplore.getState().flip()
      }
    }
    // capture phase: runs before Radix closes an open popover, so the check above sees it
    window.addEventListener('keydown', onKey, true)
    return () => window.removeEventListener('keydown', onKey, true)
  }, [])
}

export function ExploreUI() {
  const narrow = useNarrow()
  const [listOpen, setListOpen] = useState(false)
  const tb = useRef<HTMLDivElement>(null)
  const [tbH, setTbH] = useState(120)
  useLayoutEffect(() => {
    if (!tb.current) return
    const ro = new ResizeObserver(([e]) => setTbH(e.borderBoxSize?.[0]?.blockSize ?? e.target.getBoundingClientRect().height))
    ro.observe(tb.current)
    return () => ro.disconnect()
  }, [narrow])
  useExploreKeys()

  // every control change rewrites stage.target
  useEffect(() => {
    const a = useExplore.subscribe(() => commit())
    const b = useUI.subscribe((s, prev) => { if (s.selected !== prev.selected || s.hovered !== prev.hovered) commit() })
    commit()
    return () => { a(); b() }
  }, [])

  const reset = () => { useExplore.getState().reset(); selectPart(null) }

  return (
    <motion.div
      initial={{ opacity: 0 }} animate={{ opacity: 1, transition: { duration: 0.6, delay: 0.25 } }} exit={{ opacity: 0, transition: { duration: 0.3 } }}
      className="pointer-events-none fixed inset-0 z-20"
      role="region"
      aria-label="Explore the movement"
    >
      {/* header */}
      <header className="absolute left-0 right-0 top-0 flex items-start justify-between gap-4 px-6 pt-5 md:px-8">
        <div>
          <p className="smallcaps text-brass">Explore</p>
          <h1 className="display mt-1 text-[1.7rem] leading-none text-ivory md:text-[2.1rem]" style={{ fontVariationSettings: '"opsz" 96' }}>{CALIBRE.name}</h1>
        </div>
        {!narrow && <Readouts className="panel pointer-events-auto px-4 py-2" />}
        <div className="flex shrink-0 items-center gap-2.5">
        <CalibreLink />
        <GitHubLink />
        <button
          type="button"
          onClick={() => exitExplore()}
          className="pointer-events-auto inline-flex shrink-0 items-center gap-2 border border-brass/60 px-3.5 py-2 font-mono text-[0.68rem] uppercase tracking-[0.16em] text-ivory transition-colors hover:bg-brass hover:text-ink"
        >
          <ArrowLeft className="size-3.5" /> Back to the tour
        </button>
        </div>
      </header>

      {narrow ? (
        <>
          {listOpen && (
            <div className="panel pointer-events-auto absolute inset-x-3 top-[148px] p-4" style={{ bottom: tbH + 20 }}>
              <PartList className="h-full" onPick={() => setListOpen(false)} />
            </div>
          )}
          <Readouts className="panel pointer-events-auto absolute inset-x-3 top-[84px] justify-between px-3 py-2 [&_dd]:text-[0.74rem]" />
          {!listOpen && (
            <div className="absolute inset-x-3 max-h-[40svh] overflow-y-auto" style={{ bottom: tbH + 20 }} data-lenis-prevent>
              <PartCard className="!p-4" />
            </div>
          )}
          <div ref={tb} className="panel pointer-events-auto absolute inset-x-3 bottom-3 flex flex-col gap-3 py-3">
            <div className="flex items-end gap-4 px-3">
              <ExplodeControl className="flex-1" />
              <SpeedControl className="w-auto flex-1" />
            </div>
            <div className="flex gap-2 overflow-x-auto px-3 [scrollbar-width:none]" data-lenis-prevent>
              <button
                type="button"
                onClick={() => setListOpen((v) => !v)}
                aria-expanded={listOpen}
                className="inline-flex h-9 shrink-0 items-center gap-2 border border-hairline px-3 font-mono text-[0.68rem] uppercase tracking-[0.12em] text-ivory-dim aria-expanded:border-brass aria-expanded:text-ivory"
              >
                <List className="size-3.5" /> Parts
              </button>
              <LayersControl />
              <FlipButton />
              <CrownButton />
              <WindButton />
              <ResetButton onReset={reset} />
            </div>
          </div>
        </>
      ) : (
        <>
          <aside className="panel pointer-events-auto absolute bottom-[104px] left-6 top-28 w-[248px] px-4 pb-2 pt-4 md:left-8">
            <PartList className="h-full pr-1" />
          </aside>
          <div className="absolute right-6 top-28 w-[340px] md:right-8">
            <PartCard />
          </div>
          <div className="panel pointer-events-auto absolute bottom-5 left-1/2 flex -translate-x-1/2 items-end gap-5 px-5 py-3">
            <ExplodeControl />
            <SpeedControl />
            <span aria-hidden className="h-9 w-px bg-hairline" />
            <div className="flex items-center gap-2">
              <LayersControl />
              <FlipButton />
              <CrownButton />
              <WindButton />
              <ResetButton onReset={reset} />
            </div>
          </div>
        </>
      )}
    </motion.div>
  )
}
