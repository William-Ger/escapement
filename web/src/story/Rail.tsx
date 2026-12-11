/**
 * Slim progress rail: one tick per chapter, the current one named. It is also navigation.
 * Wide screens: vertical on the right edge. Narrow: a hairline across the top.
 */
import { motion, useScroll, useSpring } from 'motion/react'
import { CHAPTERS, plateNo } from '@/content/chapters'
import { useUI } from '@/state/stage'
import { scrollToChapter } from './shell'
import { hrefForChapter } from '@/content/routes'

/** Rail items are real links (each chapter has an address) that scroll in place on a plain click. */
function go(e: React.MouseEvent, i: number) {
  if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button !== 0) return
  e.preventDefault()
  scrollToChapter(i)
}
import { cn } from '@/ui/lib/utils'

export function Rail() {
  const chapter = useUI((s) => s.chapter)
  const { scrollYProgress } = useScroll()
  const fill = useSpring(scrollYProgress, { stiffness: 120, damping: 30, mass: 0.4 })
  const ruby = CHAPTERS[chapter]?.accent === 'ruby'

  return (
    <>
      {/* wide */}
      <nav aria-label="Chapters" className="pointer-events-none fixed right-6 top-1/2 z-30 hidden -translate-y-1/2 md:block">
        <div className="relative flex h-[min(62svh,520px)] flex-col justify-between">
          <span aria-hidden className="absolute bottom-0 right-[3px] top-0 w-px bg-hairline" />
          <motion.span aria-hidden className="absolute right-[3px] top-0 h-full w-px origin-top bg-brass" style={{ scaleY: fill }} />
          {CHAPTERS.map((c, i) => {
            const active = i === chapter
            return (
              <a
                key={c.id}
                href={hrefForChapter(c.id)}
                onClick={(e) => go(e, i)}
                aria-current={active ? 'step' : undefined}
                aria-label={`${plateNo(i)}: ${c.title}`}
                className="group pointer-events-auto relative flex h-5 items-center justify-end gap-3 pl-6"
              >
                <span
                  className={cn(
                    'smallcaps whitespace-nowrap transition-all duration-500',
                    active ? 'translate-x-0 opacity-100' : 'translate-x-1 opacity-0 group-hover:translate-x-0 group-hover:opacity-70 group-focus-visible:opacity-70',
                    active ? (ruby ? 'text-ruby-bright' : 'text-brass') : 'text-ivory-dim',
                  )}
                >
                  <span className="mr-2 text-ivory-faint">{String(i).padStart(2, '0')}</span>{c.rail}
                </span>
                <span
                  aria-hidden
                  className={cn(
                    'relative block h-px transition-all duration-500',
                    active ? 'w-4 bg-brass' : i < chapter ? 'w-2 bg-brass/70' : 'w-2 bg-ivory-faint/70 group-hover:bg-ivory',
                  )}
                />
              </a>
            )
          })}
        </div>
      </nav>

      {/* narrow */}
      <nav aria-label="Chapters" className="pointer-events-none fixed inset-x-0 top-0 z-30 md:hidden">
        <div className="relative mx-4 mt-3 flex items-center justify-between">
          <span aria-hidden className="absolute inset-x-0 top-1/2 h-px bg-hairline" />
          <motion.span aria-hidden className="absolute left-0 top-1/2 h-px w-full origin-left bg-brass" style={{ scaleX: fill }} />
          {CHAPTERS.map((c, i) => (
            <a
              key={c.id}
              href={hrefForChapter(c.id)}
              onClick={(e) => go(e, i)}
              aria-current={i === chapter ? 'step' : undefined}
              aria-label={`${plateNo(i)}: ${c.title}`}
              className="pointer-events-auto relative flex h-6 w-5 items-center justify-center"
            >
              <span aria-hidden className={cn('block w-px transition-all', i === chapter ? 'h-3 bg-brass' : i < chapter ? 'h-1.5 bg-brass/70' : 'h-1.5 bg-ivory-faint')} />
            </a>
          ))}
        </div>
        <p className={cn('smallcaps mx-4 mt-1 text-[0.625rem]', ruby ? 'text-ruby-bright' : 'text-brass')} aria-live="polite">
          {plateNo(chapter)} — {CHAPTERS[chapter]?.title}
        </p>
      </nav>
    </>
  )
}
