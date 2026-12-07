/**
 * Loading veil driven by `telemetry.loaded`: a seconds track whose sixty ticks fill as the
 * engine reports progress. `?skipload` bypasses it (test-only: the placeholder engine never
 * reports progress).
 */
import { useEffect, useRef, useState } from 'react'
import { AnimatePresence, motion } from 'motion/react'
import { telemetry } from '@/state/stage'
import { useShell } from './shell'
import { CALIBRE } from '@/calibre'

const TICKS = 60
const R = 64

export function Loader() {
  const ready = useShell((s) => s.ready)
  const setReady = useShell((s) => s.setReady)
  const [lit, setLit] = useState(0)
  const pct = useRef<HTMLSpanElement>(null)

  useEffect(() => {
    if (new URLSearchParams(location.search).has('skipload')) { setReady(); return }
    let raf = 0
    let shown = 0
    let doneAt = 0
    const loop = (t: number) => {
      const target = Math.min(1, Math.max(0, telemetry.loaded || 0))
      shown += (target - shown) * 0.12
      if (target >= 1 && shown > 0.995) shown = 1
      setLit(Math.round(shown * TICKS))
      if (pct.current) pct.current.textContent = String(Math.round(shown * 100)).padStart(2, '0')
      if (shown >= 1) {
        doneAt ||= t
        if (t - doneAt > 350) { setReady(); return }
      }
      raf = requestAnimationFrame(loop)
    }
    raf = requestAnimationFrame(loop)
    return () => cancelAnimationFrame(raf)
  }, [setReady])

  return (
    <AnimatePresence>
      {!ready && (
        <motion.div
          key="loader"
          role="progressbar"
          aria-label="Loading the watch"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={Math.round((lit / TICKS) * 100)}
          className="fixed inset-0 z-50 flex items-center justify-center bg-ink"
          exit={{ opacity: 0, transition: { duration: 0.9, ease: [0.22, 1, 0.36, 1] } }}
        >
          <div className="flex flex-col items-center">
            <div className="relative size-[168px]">
              <svg viewBox="-84 -84 168 168" className="absolute inset-0" aria-hidden>
                <circle r={R + 10} fill="none" stroke="rgb(236 230 216 / 0.08)" strokeWidth="0.75" />
                {Array.from({ length: TICKS }, (_, i) => {
                  const a = (i / TICKS) * Math.PI * 2 - Math.PI / 2
                  const long = i % 5 === 0
                  const r0 = long ? R - 7 : R - 3.5
                  return (
                    <line
                      key={i}
                      x1={Math.cos(a) * r0} y1={Math.sin(a) * r0}
                      x2={Math.cos(a) * R} y2={Math.sin(a) * R}
                      stroke={i < lit ? '#c9a25a' : 'rgb(236 230 216 / 0.18)'}
                      strokeWidth={long ? 1.1 : 0.7}
                    />
                  )
                })}
              </svg>
              <div className="absolute inset-0 flex flex-col items-center justify-center">
                <span className="font-mono text-2xl tracking-tight text-ivory tabular"><span ref={pct}>00</span><span className="text-ivory-faint">%</span></span>
              </div>
            </div>
            <p className="smallcaps mt-8 text-ivory-faint">Assembling {CALIBRE.name}</p>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  )
}
