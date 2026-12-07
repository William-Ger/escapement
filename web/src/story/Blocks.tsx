/** Renderers for the copy blocks in src/content/chapters.ts, with their entrance motion. */
import { useEffect, useRef, useState } from 'react'
import { animate, motion, useInView, useReducedMotion, type Variants } from 'motion/react'
import type { Block, Spec } from '@/content/chapters'
import { cn } from '@/ui/lib/utils'

const EASE = [0.22, 1, 0.36, 1] as const

export const stagger: Variants = {
  hidden: {},
  show: { transition: { staggerChildren: 0.085, delayChildren: 0.05 } },
}
export const line: Variants = {
  hidden: { opacity: 0, y: 16, filter: 'blur(3px)' },
  show: { opacity: 1, y: 0, filter: 'blur(0px)', transition: { duration: 0.9, ease: EASE } },
}
export const fade: Variants = {
  hidden: { opacity: 0 },
  show: { opacity: 1, transition: { duration: 0.9, ease: EASE } },
}

/** A hairline that draws itself from the left. */
export function Rule({ className, tone = 'brass' }: { className?: string; tone?: 'brass' | 'ruby' | 'faint' }) {
  return (
    <motion.span
      aria-hidden
      className={cn('block h-px origin-left', tone === 'brass' ? 'bg-brass/70' : tone === 'ruby' ? 'bg-ruby' : 'bg-hairline', className)}
      variants={{ hidden: { scaleX: 0 }, show: { scaleX: 1, transition: { duration: 1.2, ease: EASE } } }}
    />
  )
}

/** Numerals that count up when they come into view. */
export function CountUp({ value, decimals = 0, group = false }: { value: number; decimals?: number; group?: boolean }) {
  const ref = useRef<HTMLSpanElement>(null)
  const inView = useInView(ref, { amount: 0.6 })
  const reduced = useReducedMotion()
  const fmt = (v: number) => (group ? Math.round(v).toLocaleString('en-US') : v.toFixed(decimals))
  const [text, setText] = useState(fmt(value))
  useEffect(() => {
    if (!inView || reduced) { setText(fmt(value)); return }
    const c = animate(0, value, { duration: 1.4, ease: EASE, onUpdate: (v) => setText(fmt(v)) })
    return () => c.stop()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [inView, value, reduced])
  return <span ref={ref} className="tabular">{text}</span>
}

const stripIn: Variants = {
  hidden: { opacity: 0 },
  show: { opacity: 1, transition: { duration: 0.6, staggerChildren: 0.07 } },
}

export function SpecStrip({ items, accent }: { items: Spec[]; accent?: 'brass' | 'ruby' }) {
  return (
    <motion.dl variants={stripIn} className="mt-8 grid grid-cols-2 gap-y-5 border-t border-hairline pt-5 sm:grid-cols-3">
      {items.map((s) => (
        <motion.div key={s.label} variants={line} className="border-l border-hairline pl-3.5 pr-2">
          <dt className="smallcaps text-ivory-faint">{s.label}</dt>
          <dd className={cn('mt-1.5 font-mono text-[0.95rem] tracking-tight', accent === 'ruby' ? 'text-ivory' : 'text-ivory')}>
            <span className={accent === 'ruby' ? 'text-ruby-bright' : 'text-brass'}>
              {typeof s.value === 'number' ? <CountUp value={s.value} decimals={s.decimals} group={s.group} /> : s.value}
            </span>
            {s.unit && <span className="ml-1.5 text-ivory-dim">{s.unit}</span>}
          </dd>
        </motion.div>
      ))}
    </motion.dl>
  )
}

function Chain({ items, result }: { items: { name: string; value?: string }[]; result?: string }) {
  return (
    <motion.ol variants={stagger} className="mt-7 flex flex-wrap items-baseline gap-x-2.5 gap-y-3 font-mono text-[0.78rem] uppercase tracking-[0.08em] text-ivory-dim">
      {items.map((it, i) => (
        <motion.li key={it.name + i} variants={line} className="flex items-baseline gap-2.5">
          <span>
            <span className="text-ivory">{it.name}</span>
            {it.value && <span className="ml-1.5 text-brass">{it.value}</span>}
          </span>
          {i < items.length - 1 && <span aria-hidden className="text-brass-dim">{result ? '+' : '→'}</span>}
        </motion.li>
      ))}
      {result && (
        <motion.li variants={line} className="flex items-baseline gap-2.5">
          <span aria-hidden className="text-brass-dim">=</span>
          <span className="display text-3xl normal-case tracking-normal text-brass">{result}</span>
        </motion.li>
      )}
    </motion.ol>
  )
}

export function BlockView({ b, accent }: { b: Block; accent?: 'brass' | 'ruby' }) {
  switch (b.k) {
    case 'lede':
      return (
        <motion.p variants={line} className="display mt-6 text-[1.45rem] leading-[1.32] text-ivory sm:text-[1.7rem]" style={{ fontVariationSettings: '"SOFT" 60, "opsz" 36' }}>
          {b.text}
        </motion.p>
      )
    case 'p':
      return <motion.p variants={line} className="mt-5 text-[1.02rem] leading-[1.72] text-ivory-dim first:mt-0 sm:text-[1.0625rem]">{b.text}</motion.p>
    case 'step':
      return (
        <motion.div variants={stagger} className="mt-2">
          <Rule tone={accent === 'ruby' ? 'ruby' : 'brass'} className="mb-5 w-16" />
          <motion.div variants={line} className="flex items-baseline gap-4">
            <span className={cn('display text-[2.1rem] leading-none tabular', accent === 'ruby' ? 'text-ruby-bright' : 'text-brass')} style={{ fontVariationSettings: '"opsz" 72' }}>{b.n}</span>
            <div>
              <h3 className="display text-[1.55rem] leading-tight text-ivory">{b.name}</h3>
              {b.sub && <p className="smallcaps mt-1 text-ivory-faint">{b.sub}</p>}
            </div>
          </motion.div>
          <motion.p variants={line} className="mt-4 text-[1.02rem] leading-[1.72] text-ivory-dim sm:text-[1.0625rem]">{b.text}</motion.p>
        </motion.div>
      )
    case 'chain':
      return <Chain items={b.items} result={b.result} />
    case 'specs':
      return <SpecStrip items={b.items} accent={accent} />
    default:
      return null
  }
}
