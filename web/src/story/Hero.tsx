/** Chapter 0 and the closing call to action. */
import { useEffect, useState } from 'react'
import { motion } from 'motion/react'
import { line, Rule, stagger } from './Blocks'
import { GitHubMark, REPO_URL } from '@/ui/GitHubLink'
import { enterExplore, scrollToChapter } from './shell'

function useNow(stepMs = 1000) {
  const [now, setNow] = useState(() => new Date())
  useEffect(() => {
    let id = 0
    const tick = () => {
      setNow(new Date())
      id = window.setTimeout(tick, stepMs - (Date.now() % stepMs) + 5)
    }
    id = window.setTimeout(tick, stepMs - (Date.now() % stepMs) + 5)
    return () => clearTimeout(id)
  }, [stepMs])
  return now
}

const partOfDay = (h: number) =>
  h < 5 ? 'at night' : h < 12 ? 'in the morning' : h < 17 ? 'in the afternoon' : h < 21 ? 'in the evening' : 'at night'

export function Hero() {
  const now = useNow()
  const h = now.getHours()
  const clock = `${((h + 11) % 12) + 1}:${String(now.getMinutes()).padStart(2, '0')}`
  const secs = now.toLocaleTimeString('en-GB', { hour12: false })
  return (
    <motion.div variants={stagger} className="relative">
      <motion.p variants={line} className="smallcaps text-brass max-md:hidden">A mechanical watch, explained</motion.p>
      <motion.h1
        id="hero-title"
        variants={line}
        className="display mt-5 text-[clamp(3.6rem,10vw,9.5rem)] leading-[0.86] text-ivory"
        style={{ fontVariationSettings: '"opsz" 144, "SOFT" 0, "WONK" 1', fontWeight: 300, letterSpacing: '-0.035em' }}
      >
        Escapement
      </motion.h1>
      <Rule className="mt-8 w-40" />
      <motion.p variants={line} className="display mt-7 text-[clamp(1.4rem,2.3vw,2rem)] leading-[1.25] text-ivory" style={{ fontStyle: 'italic', fontVariationSettings: '"opsz" 48, "SOFT" 80' }}>
        It is <time dateTime={now.toISOString()} className="not-italic text-brass tabular">{clock}</time> {partOfDay(h)}. No battery was involved.
      </motion.p>
      <motion.p variants={line} className="measure mt-5 text-[1.0625rem] leading-[1.7] text-ivory-dim">
        The watch on this page keeps your time with a coiled spring, a train of brass wheels and a balance swinging five beats a second. Scroll, and we will take it apart one plate at a time.
      </motion.p>
      <motion.div variants={line} className="mt-8 flex flex-wrap gap-x-5 gap-y-2 font-mono text-[0.7rem] uppercase tracking-[0.14em] text-ivory-faint">
        <span>Hand-wound</span><span aria-hidden className="text-brass-dim">·</span>
        <span>17 jewels</span><span aria-hidden className="text-brass-dim">·</span>
        <span>18,000 beats / h</span><span aria-hidden className="text-brass-dim">·</span>
        <span>45 h reserve</span><span aria-hidden className="text-brass-dim">·</span>
        <span className="tabular text-ivory-dim" aria-label="Local time">{secs}</span>
      </motion.div>
    </motion.div>
  )
}

export function ScrollCue() {
  return (
    <motion.div
      aria-hidden
      className="pointer-events-none absolute bottom-8 left-1/2 flex -translate-x-1/2 flex-col items-center gap-3 max-md:hidden"
      initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 1.4, duration: 1 }}
    >
      <span className="smallcaps text-ivory-faint">Scroll</span>
      <span className="relative block h-12 w-px overflow-hidden bg-hairline">
        <motion.span
          className="absolute inset-x-0 top-0 h-4 bg-brass"
          animate={{ y: ['-100%', '300%'] }}
          transition={{ duration: 2.2, repeat: Infinity, ease: 'easeInOut' }}
        />
      </span>
    </motion.div>
  )
}

export function Cta() {
  return (
    <motion.div variants={stagger} className="text-center">
      <Rule className="mx-auto mb-8 w-24 origin-center" />
      <motion.p variants={line} className="display text-[clamp(1.6rem,2.6vw,2.3rem)] leading-[1.25] text-ivory" style={{ fontStyle: 'italic', fontVariationSettings: '"opsz" 48, "SOFT" 80' }}>
        Energy, held carefully and let go in equal pieces, is time.
      </motion.p>
      <motion.p variants={line} className="mx-auto mt-5 max-w-[30em] text-[1.0625rem] leading-[1.7] text-ivory-dim">
        Now take it apart yourself: turn it over, pull the layers away, slow the balance to a crawl or run a day in a minute.
      </motion.p>
      <motion.div variants={line} className="pointer-events-auto mt-9 flex flex-wrap items-center justify-center gap-4">
        <button
          type="button"
          onClick={() => enterExplore()}
          className="group inline-flex items-center gap-3 border border-brass bg-brass/10 px-7 py-3.5 font-mono text-[0.8rem] uppercase tracking-[0.16em] text-ivory transition-colors hover:bg-brass hover:text-ink focus-visible:bg-brass focus-visible:text-ink"
        >
          Explore the movement
          <span aria-hidden className="transition-transform group-hover:translate-x-1">→</span>
        </button>
        <button type="button" onClick={() => scrollToChapter(0)} className="font-mono text-[0.72rem] uppercase tracking-[0.16em] text-ivory-faint underline-offset-4 hover:text-ivory hover:underline">
          Back to the top
        </button>
      </motion.div>
      <motion.p variants={line} className="pointer-events-auto mx-auto mt-10 max-w-[34em] text-[0.95rem] leading-[1.7] text-ivory-faint">
        The whole watch is open source. The Blender file, every part and this site are on{' '}
        <a href={REPO_URL} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1.5 text-ivory-dim underline decoration-brass/60 underline-offset-4 transition-colors hover:text-ivory">
          <GitHubMark className="size-3.5" /> GitHub
        </a>
        , free to reuse.
      </motion.p>
    </motion.div>
  )
}
