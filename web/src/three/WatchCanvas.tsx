/**
 * Fixed full-viewport canvas behind the story. In story mode it ignores pointer and scroll
 * events; in explore mode it takes them (orbit, hover, select).
 */
import { useCallback, useMemo, useRef, useState } from 'react'
import { Canvas } from '@react-three/fiber'
import { PerformanceMonitor } from '@react-three/drei'
import * as THREE from 'three'
import { defaultPose, stage, telemetry, useUI } from '@/state/stage'
import { Scene, BACKGROUND } from './Scene'
import { LabelOverlay } from './labels'
import { engine, DEBUG } from './engine'
import type { Quality } from './post'

declare global {
  interface Window { __watch?: Record<string, unknown> }
}

if (import.meta.env.DEV && typeof window !== 'undefined') {
  window.__watch = { stage, telemetry, useUI, defaultPose, engine }
}

const DPR_MAX = typeof window !== 'undefined' ? Math.min(2, window.devicePixelRatio || 1) : 1
const QUERY = typeof window !== 'undefined' ? new URLSearchParams(window.location.search) : new URLSearchParams()
/** ?dpr=1 pins the pixel ratio and disables adaptation (harness) */
const PINNED_DPR = QUERY.has('dpr') ? Number(QUERY.get('dpr')) : null
// (AO sample count is fixed: changing it recompiles the AO shader, a 100 ms+ stall)
const LADDER = [
  // resolution is the last thing to go: shed effects at full pixel ratio first
  { dpr: 2, ao: true, bloom: true },
  { dpr: 2, ao: false, bloom: true },
  { dpr: 2, ao: false, bloom: false },
  { dpr: 1.75, ao: false, bloom: false },
  { dpr: 1.5, ao: false, bloom: false },
  { dpr: 1.25, ao: false, bloom: false },
  { dpr: 1, ao: false, bloom: false },
]

export function WatchCanvas() {
  const mode = useUI((s) => s.mode)
  // quality ladder: drop AO first, then bloom, then pixel ratio (one rung per ~1 s decision)
  const [level, setLevel] = useState(0)
  const rung = PINNED_DPR !== null ? { dpr: PINNED_DPR, ao: true, bloom: true } : LADDER[level]
  const dpr = Math.min(DPR_MAX, rung.dpr)
  const quality = useMemo<Quality>(() => ({ ao: rung.ao, bloom: rung.bloom }), [rung.ao, rung.bloom])
  engine.dpr = dpr

  // a rung change resizes every buffer (one slow frame), so ignore the next second; climbing back
  // up needs 8 s of headroom after the last drop (doubling each time a climb fails), which stops oscillation
  const lastChange = useRef(0)
  const lastDrop = useRef(0)
  const climbWait = useRef(8000)
  const climbed = useRef(false)
  const onDecline = useCallback(() => {
    const now = performance.now()
    if (PINNED_DPR !== null || now - lastChange.current < 1000) return
    lastChange.current = lastDrop.current = now
    // dropping straight after a climb means the higher rung does not hold: wait twice as long next time
    if (climbed.current) climbWait.current *= 2
    climbed.current = false
    setLevel((l) => Math.min(LADDER.length - 1, l + 1))
  }, [])
  const onIncline = useCallback(() => {
    const now = performance.now()
    if (PINNED_DPR !== null || now - lastChange.current < 1000 || now - lastDrop.current < climbWait.current) return
    lastChange.current = now
    climbed.current = true
    setLevel((l) => Math.max(0, l - 1))
  }, [])

  return (
    <>
      <div
        data-engine="canvas"
        style={{ position: 'fixed', inset: 0, zIndex: 0, pointerEvents: mode === 'explore' ? 'auto' : 'none', background: `#${BACKGROUND.getHexString()}` }}
      >
        <Canvas
          dpr={dpr}
          flat
          shadows={DEBUG.has('noshadow') ? false : { type: THREE.PCFShadowMap }}
          gl={{ antialias: false, alpha: false, stencil: false, powerPreference: 'high-performance' }}
          camera={{ fov: 28, near: 1, far: 1000, position: [0, 130, 80] }}
          onCreated={({ gl }) => {
            gl.transmissionResolutionScale = 0.5
            const ctx = gl.getContext()
            const ext = ctx.getExtension('WEBGL_debug_renderer_info')
            engine.gpu = ext ? String(ctx.getParameter(ext.UNMASKED_RENDERER_WEBGL)) : 'unknown'
          }}
          style={{ touchAction: mode === 'explore' ? 'none' : 'auto' }}
        >
          <PerformanceMonitor ms={200} iterations={5} flipflops={Infinity} threshold={0.6} bounds={() => [55, 59]} onDecline={onDecline} onIncline={onIncline} />
          <Scene quality={quality} explore={mode === 'explore'} />
        </Canvas>
      </div>
      <LabelOverlay />
    </>
  )
}
