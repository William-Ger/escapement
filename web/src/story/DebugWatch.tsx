/**
 * DEV ONLY (`?debugwatch`): draws where the watch should land on screen, from stage.target's
 * camera (distance, fov, shift), so copy/watch overlap can be checked before the engine renders.
 * Assumes shift is a fraction of the full viewport and SHIFT_UP sign (see content/poses.ts).
 */
import { useEffect, useRef } from 'react'
import { stage } from '@/state/stage'
import { SHIFT_UP } from '@/content/poses'

const CASE_R = 21.5

export function DebugWatch() {
  const ring = useRef<HTMLDivElement>(null)
  const dot = useRef<HTMLDivElement>(null)
  const txt = useRef<HTMLDivElement>(null)
  useEffect(() => {
    let raf = 0
    const loop = () => {
      const c = stage.target.cam
      const w = innerWidth, h = innerHeight
      const halfH = c.dist * Math.tan((c.fov * Math.PI) / 360)
      const rPx = (CASE_R / halfH) * (h / 2)
      const x = w / 2 + c.shift[0] * w
      const y = h / 2 - c.shift[1] * SHIFT_UP * h
      const squash = Math.max(0.15, Math.sin((c.el * Math.PI) / 180))
      if (ring.current) Object.assign(ring.current.style, { left: `${x - rPx}px`, top: `${y - rPx * squash}px`, width: `${rPx * 2}px`, height: `${rPx * 2 * squash}px` })
      if (dot.current) Object.assign(dot.current.style, { left: `${x - 3}px`, top: `${y - 3}px` })
      if (txt.current) txt.current.textContent = `dist ${c.dist.toFixed(0)} el ${c.el.toFixed(0)} az ${c.az.toFixed(0)} flip ${stage.target.flip.toFixed(2)} ts ${stage.target.timeScale.toPrecision(2)} focus ${stage.target.focus.join(',')} labels ${stage.target.labels.map((l) => l.title).join(' | ')}`
      raf = requestAnimationFrame(loop)
    }
    raf = requestAnimationFrame(loop)
    return () => cancelAnimationFrame(raf)
  }, [])
  return (
    <div aria-hidden className="pointer-events-none fixed inset-0 z-[5]">
      <div ref={ring} className="absolute rounded-full border border-dashed border-[#5a7cc9]/70 bg-[#5a7cc9]/[0.07]" />
      <div ref={dot} className="absolute size-1.5 rounded-full bg-[#5a7cc9]" />
      <div ref={txt} className="absolute bottom-1 left-1 max-w-[70vw] font-mono text-[9px] text-[#7d9be0]/80" />
    </div>
  )
}
