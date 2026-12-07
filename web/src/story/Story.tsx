/**
 * The scrolling story: one tall section per chapter, one block per beat. Beat blocks are
 * measured so the scroll → pose timeline knows where each beat sits on the page; Framer
 * Motion's useScroll drives `commit()` on every scroll change.
 */
import { useEffect, useLayoutEffect, useRef } from 'react'
import { motion, useMotionValueEvent, useScroll } from 'motion/react'
import { CHAPTERS, plateNo, type Chapter } from '@/content/chapters'
import { useUI } from '@/state/stage'
import { BlockView, line, Rule, stagger } from './Blocks'
import { Cta, Hero, ScrollCue } from './Hero'
import { commit, metrics } from './shell'
import { useNarrow } from './useNarrow'
import { cn } from '@/ui/lib/utils'

const beatEls: (HTMLElement | null)[] = []

function measure() {
  const y = window.scrollY
  metrics.centres = beatEls.map((el) => {
    if (!el) return 0
    const r = el.getBoundingClientRect()
    return r.top + y + r.height / 2
  })
  commit()
}

function columnClass(side: Chapter['side']) {
  // wide screens: copy beside the watch; narrow: full width bottom sheet
  if (side === 'center') return 'md:mx-auto md:items-center md:text-center'
  if (side === 'right') return 'md:ml-auto md:mr-[clamp(12.5rem,15vw,16rem)]'
  return 'md:ml-[clamp(1.5rem,7vw,8rem)]'
}

function ChapterHead({ ci, ch }: { ci: number; ch: Chapter }) {
  const ruby = ch.accent === 'ruby'
  return (
    <>
      <motion.p variants={line} className={cn('smallcaps flex items-center gap-3', ruby ? 'text-ruby-bright' : 'text-brass')}>
        <span>{plateNo(ci)}</span>
        <Rule tone={ruby ? 'ruby' : 'brass'} className="w-8" />
        <span>{ch.title}</span>
      </motion.p>
      <motion.h2
        id={`ch-${ch.id}`}
        variants={line}
        className="display mt-4 text-[clamp(2.5rem,5.2vw,4.6rem)] leading-[0.95] text-ivory"
        style={{ fontVariationSettings: '"opsz" 144, "SOFT" 20', fontWeight: 340, letterSpacing: '-0.025em' }}
      >
        {ch.title}
      </motion.h2>
    </>
  )
}

export function Story() {
  const { scrollY } = useScroll()
  useMotionValueEvent(scrollY, 'change', () => commit())
  const root = useRef<HTMLDivElement>(null)
  const mode = useUI((s) => s.mode)
  const narrow = useNarrow()

  useLayoutEffect(() => {
    measure()
    const ro = new ResizeObserver(() => measure())
    if (root.current) ro.observe(root.current)
    const onResize = () => measure()
    window.addEventListener('resize', onResize)
    document.fonts?.ready.then(() => measure())
    return () => { ro.disconnect(); window.removeEventListener('resize', onResize) }
  }, [])

  useEffect(() => { if (mode === 'story') measure() }, [mode])

  let flat = 0
  return (
    <div
      ref={root}
      inert={mode === 'explore'}
      aria-hidden={mode === 'explore'}
      className={cn('relative transition-opacity duration-700', mode === 'explore' && 'opacity-0')}
    >
      {CHAPTERS.map((ch, ci) => (
        <section key={ch.id} aria-labelledby={ci === 0 ? 'hero-title' : `ch-${ch.id}`} data-chapter={ci} className="relative">
          {ch.beats.map((b, bi) => {
            const k = flat++
            const isHero = b.blocks[0]?.k === 'hero'
            const isCta = b.blocks[0]?.k === 'cta'
            return (
              <div
                key={bi}
                ref={(el) => { beatEls[k] = el }}
                data-beat={k}
                className={cn(
                  'relative flex flex-col justify-center px-6 sm:px-10 md:px-0',
                  isHero ? 'min-h-[100svh] max-md:justify-end max-md:pb-[8svh]' : 'min-h-[var(--beat)]',
                )}
                style={{ ['--beat' as string]: `calc(${narrow ? 78 : 92}svh * ${b.size ?? 1})` }}
              >
                <motion.div
                  variants={stagger}
                  initial="hidden"
                  whileInView="show"
                  viewport={{ amount: 0.18, margin: narrow ? '-42% 0px -2% 0px' : '-10% 0px -10% 0px' }}
                  className={cn(
                    'copy relative flex w-full flex-col md:w-[min(34em,40vw)]',
                    isCta ? 'md:mx-auto md:w-[min(40em,60vw)] md:translate-y-[25svh]' : columnClass(ch.side),
                    isHero && 'md:w-[min(44em,48vw)]',
                  )}
                >
                  {isHero ? <Hero /> : isCta ? <Cta /> : (
                    <>
                      {b.head && <ChapterHead ci={ci} ch={ch} />}
                      {b.blocks.map((bl, i) => <BlockView key={i} b={bl} accent={ch.accent} />)}
                    </>
                  )}
                </motion.div>
                {isHero && <ScrollCue />}
              </div>
            )
          })}
        </section>
      ))}
      {/* room for the last beat to reach the reading line */}
      <div aria-hidden className="h-[30svh]" />
    </div>
  )
}
