/**
 * Leader-line callouts anchored on part centres. <LabelOverlay> is plain DOM over the canvas;
 * <LabelDriver> (inside the Canvas) projects anchors every frame and writes positions straight
 * into the DOM (no React renders per frame).
 */
import { useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import * as THREE from 'three'
import type { Rig } from './rig'

const MAX = 8

interface Slot {
  box: HTMLDivElement | null
  title: HTMLDivElement | null
  sub: HTMLDivElement | null
  line: SVGPolylineElement | null
  dot: SVGCircleElement | null
  key: string
  alpha: number
  x: number
  y: number
}

const slots: Slot[] = Array.from({ length: MAX }, () => ({ box: null, title: null, sub: null, line: null, dot: null, key: '', alpha: 0, x: 0, y: 0 }))

export function LabelOverlay() {
  return (
    <div data-engine="labels" style={{ position: 'fixed', inset: 0, pointerEvents: 'none', zIndex: 1 }} aria-hidden>
      <svg style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', overflow: 'visible' }}>
        {slots.map((s, i) => (
          <g key={i}>
            <polyline ref={(el) => { s.line = el }} fill="none" stroke="rgba(240,232,214,0.72)" strokeWidth={0.75} opacity={0} />
            <circle ref={(el) => { s.dot = el }} r={2.2} fill="rgba(240,232,214,0.95)" opacity={0} />
          </g>
        ))}
      </svg>
      {slots.map((s, i) => (
        <div
          key={i}
          ref={(el) => { s.box = el }}
          style={{
            position: 'absolute', left: 0, top: 0, opacity: 0, whiteSpace: 'nowrap',
            color: 'rgba(242,235,220,0.96)', textShadow: '0 1px 6px rgba(0,0,0,0.65)',
            fontFamily: 'ui-monospace, "SF Mono", "JetBrains Mono", Menlo, monospace',
            willChange: 'transform, opacity',
          }}
        >
          <div ref={(el) => { s.title = el }} style={{ fontSize: 12, letterSpacing: '0.12em', fontVariant: 'all-small-caps', fontWeight: 500 }} />
          <div ref={(el) => { s.sub = el }} style={{ fontSize: 10.5, letterSpacing: '0.02em', opacity: 0.62, marginTop: 2 }} />
        </div>
      ))}
    </div>
  )
}

export function LabelDriver({ rig }: { rig: React.RefObject<Rig | null> }) {
  const camera = useThree((s) => s.camera)
  const size = useThree((s) => s.size)
  const tmp = useRef(new THREE.Vector3())
  const ctr = useRef(new THREE.Vector3())

  useFrame((_, dt) => {
    const r = rig.current
    if (!r) return
    const labels = r.labels ?? []
    const W = size.width, H = size.height
    // screen centre of the watch, to push labels outwards from it
    const c = ctr.current.copy(r.targetWorld).project(camera)
    const cx = (c.x * 0.5 + 0.5) * W, cy = (-c.y * 0.5 + 0.5) * H
    const placed: { side: number; y: number; i: number }[] = []
    const k = 1 - Math.exp(-dt * 10)
    for (let i = 0; i < MAX; i++) {
      const s = slots[i]
      const L = labels[i]
      const key = L ? `${L.part}|${L.title}|${L.sub ?? ''}` : ''
      if (key !== s.key) {
        // fade out, then swap the text while invisible
        s.alpha = Math.max(0, s.alpha - dt * 6)
        if (s.alpha <= 0.01) {
          s.key = key
          if (s.title) s.title.textContent = L?.title ?? ''
          if (s.sub) { s.sub.textContent = L?.sub ?? ''; s.sub.style.display = L?.sub ? 'block' : 'none' }
        }
      }
      const p = L && s.key === key ? r.partCenter(L.part, tmp.current, L.at) : null
      let visible = false
      if (p) {
        p.project(camera)
        visible = p.z < 1 && Math.abs(p.x) < 1.2 && Math.abs(p.y) < 1.2
        if (visible) {
          const ax = (p.x * 0.5 + 0.5) * W, ay = (-p.y * 0.5 + 0.5) * H
          let dx = ax - cx, dy = ay - cy
          const dl = Math.hypot(dx, dy)
          if (dl < 1) { dx = 1; dy = -0.3 } else { dx /= dl; dy /= dl }
          const side = dx >= 0 ? 1 : -1
          const reach = 64 + 40 * Math.abs(dy)
          let ex = ax + dx * reach, ey = ay + dy * reach * 0.8
          // keep apart from labels already placed on the same side
          for (const q of placed) if (q.side === side && Math.abs(q.y - ey) < 34) ey = q.y + (ey >= q.y ? 34 : -34)
          ex = Math.min(W - 24, Math.max(24, ex))
          ey = Math.min(H - 24, Math.max(24, ey))
          placed.push({ side, y: ey, i })
          const tx = ex + side * 22
          s.x += (tx - s.x) * (s.alpha < 0.05 ? 1 : k)
          s.y += (ey - s.y) * (s.alpha < 0.05 ? 1 : k)
          if (s.line) s.line.setAttribute('points', `${ax},${ay} ${ex},${s.y} ${s.x},${s.y}`)
          if (s.dot) { s.dot.setAttribute('cx', String(ax)); s.dot.setAttribute('cy', String(ay)) }
          if (s.box) {
            const w = s.box.offsetWidth
            const bx = side > 0 ? s.x + 6 : s.x - 6 - w
            s.box.style.transform = `translate(${bx}px, ${s.y - 9}px)`
            s.box.style.textAlign = side > 0 ? 'left' : 'right'
          }
        }
      }
      if (key === s.key) s.alpha = Math.min(1, s.alpha + dt * (visible ? 4 : -6))
      if (!visible && key === s.key) s.alpha = Math.max(0, s.alpha - dt * 6)
      const a = String(Math.max(0, Math.min(1, s.alpha)))
      if (s.box) s.box.style.opacity = a
      if (s.line) s.line.setAttribute('opacity', a)
      if (s.dot) s.dot.setAttribute('opacity', a)
    }
  })
  return null
}
