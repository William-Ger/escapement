/** Part list grouped by system, and the info card for the selected part. */
import { useEffect, useMemo, useRef } from 'react'
import { motion, AnimatePresence } from 'motion/react'
import { X } from 'lucide-react'
import { PARTS } from '@/data/parts'
import { useUI } from '@/state/stage'
import { CHAPTERS, plateNo } from '@/content/chapters'
import { PART_COPY, SYSTEMS, partName } from '@/content/parts'
import { exitExplore } from '@/story/shell'
import { revealPart } from './store'
import { cn } from '@/ui/lib/utils'

/** Parts in list order (by system), used for arrow-key stepping too. */
export const LIST = SYSTEMS.map((s) => ({ ...s, parts: PARTS.filter((p) => s.groups.includes(p.group)) }))
export const ORDER = LIST.flatMap((s) => s.parts.map((p) => p.id))

export function selectPart(id: string | null) {
  if (id) revealPart(id)
  useUI.getState().select(id)
}

export function PartList({ className, onPick }: { className?: string; onPick?: () => void }) {
  const selected = useUI((s) => s.selected)
  const hovered = useUI((s) => s.hovered)
  const hover = useUI((s) => s.hover)
  const refs = useRef<Record<string, HTMLButtonElement | null>>({})

  useEffect(() => {
    if (!selected) return
    const el = refs.current[selected]
    el?.scrollIntoView({ block: 'center', behavior: 'smooth' })
    // keyboard stepping: keep DOM focus (and so hover) on the selected item
    if (document.activeElement?.closest('nav[aria-label="Parts"]')) el?.focus({ preventScroll: true })
  }, [selected])

  return (
    <nav aria-label="Parts" className={cn('overflow-y-auto overscroll-contain', className)} data-lenis-prevent>
      {LIST.map((sys) => (
        <section key={sys.id} className="mb-5" aria-labelledby={`sys-${sys.id}`}>
          <h3 id={`sys-${sys.id}`} className="smallcaps mb-1.5 flex items-center gap-2 text-brass">
            {sys.title}
            <span aria-hidden className="h-px flex-1 bg-hairline" />
          </h3>
          <ul>
            {sys.parts.map((p) => {
              const active = selected === p.id
              const hot = hovered === p.id
              return (
                <li key={p.id}>
                  <button
                    ref={(el) => { refs.current[p.id] = el }}
                    type="button"
                    aria-pressed={active}
                    onClick={() => { selectPart(active ? null : p.id); onPick?.() }}
                    onPointerEnter={() => hover(p.id)}
                    onPointerLeave={() => hover(null)}
                    onFocus={() => hover(p.id)}
                    onBlur={() => hover(null)}
                    className={cn(
                      'group flex w-full items-center gap-2.5 py-[5px] pr-2 text-left text-[0.88rem] leading-tight transition-colors',
                      active ? 'text-ivory' : hot ? 'text-ivory' : 'text-ivory-dim hover:text-ivory',
                    )}
                  >
                    <span aria-hidden className={cn('h-px shrink-0 transition-all', active ? 'w-4 bg-brass' : hot ? 'w-3 bg-ivory' : 'w-2 bg-ivory-faint/60')} />
                    {partName(p.id)}
                  </button>
                </li>
              )
            })}
          </ul>
        </section>
      ))}
    </nav>
  )
}

export function PartCard({ className }: { className?: string }) {
  const selected = useUI((s) => s.selected)
  const copy = selected ? PART_COPY[selected] : null
  const sys = useMemo(() => (selected ? LIST.find((s) => s.parts.some((p) => p.id === selected)) : null), [selected])
  const ch = copy && copy.chapter != null ? CHAPTERS[copy.chapter] : null

  return (
    <AnimatePresence mode="wait">
      {selected && copy ? (
        <motion.article
          key={selected}
          initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -6 }}
          transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
          aria-live="polite"
          className={cn('panel pointer-events-auto relative p-5', className)}
        >
          <button
            type="button"
            onClick={() => selectPart(null)}
            aria-label="Clear selection"
            className="absolute right-3 top-3 p-1.5 text-ivory-faint hover:text-ivory"
          >
            <X className="size-4" />
          </button>
          <p className="smallcaps text-brass">{sys?.title}</p>
          <h2 className="display mt-2 pr-8 text-[1.9rem] leading-[1.05] text-ivory" style={{ fontVariationSettings: '"opsz" 72' }}>{partName(selected)}</h2>
          <span aria-hidden className="mt-4 block h-px w-12 bg-brass/70" />
          <p className="mt-4 text-[0.95rem] leading-[1.65] text-ivory-dim">{copy.what}</p>
          {copy.numbers.length > 0 && (
            <dl className="mt-5 grid grid-cols-2 gap-y-3 border-t border-hairline pt-4">
              {copy.numbers.map(([k, v]) => (
                <div key={k} className="border-l border-hairline pl-3">
                  <dt className="smallcaps text-ivory-faint">{k}</dt>
                  <dd className="mt-1 font-mono text-[0.9rem] text-brass">{v}</dd>
                </div>
              ))}
            </dl>
          )}
          {ch && copy.chapter != null && <div className="mt-5 flex flex-col items-start gap-2 border-t border-hairline pt-4">
            <p className="smallcaps text-ivory-faint">{plateNo(copy.chapter)} — {ch.title}</p>
            <button
              type="button"
              onClick={() => exitExplore(copy.chapter)}
              className="smallcaps shrink-0 text-ivory underline decoration-brass/60 underline-offset-4 hover:text-brass"
            >
              Replay chapter →
            </button>
          </div>}
        </motion.article>
      ) : (
        <motion.div
          key="empty"
          initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
          className={cn('pointer-events-none p-1', className)}
        >
          <p className="smallcaps text-ivory-faint">No part selected</p>
          <p className="mt-2 max-w-[22em] text-[0.9rem] leading-[1.6] text-ivory-dim">
            Pick a part from the list or click it on the watch. Drag to turn the watch, scroll to zoom. Arrow keys step through the parts; F turns it over; Esc clears.
          </p>
        </motion.div>
      )}
    </AnimatePresence>
  )
}
