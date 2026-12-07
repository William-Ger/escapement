/**
 * Procedural finishing textures (generated in finishes.worker.ts) wrapped as three DataTextures.
 * UVs are the planar movement UVs (u = x/40 + 0.5, v = y/40 + 0.5 in part-local mm); each finish
 * declares the mm span its texture covers and is mapped on with the texture's own repeat/offset.
 */
import * as THREE from 'three'

export type FinishId = 'geneva' | 'perlage' | 'snailing' | 'circular' | 'sunburst' | 'brushed' | 'dial' | 'leather'
export const FINISH_IDS: FinishId[] = ['circular', 'geneva', 'perlage', 'snailing', 'sunburst', 'dial', 'brushed', 'leather']

export interface FinishData {
  id: FinishId
  size: number
  span: number
  tile: boolean
  normal: Uint8Array
  rough: Uint8Array
  aniso: Uint8Array | null
}

export interface FinishMaps {
  id: FinishId
  normal: THREE.DataTexture
  rough: THREE.DataTexture
  aniso: THREE.DataTexture | null
}

const UV_SPAN = 40

function tex(d: FinishData, data: Uint8Array, maxAniso: number) {
  const t = new THREE.DataTexture(data, d.size, d.size, THREE.RGBAFormat, THREE.UnsignedByteType)
  t.colorSpace = THREE.NoColorSpace
  t.flipY = false
  t.generateMipmaps = true
  t.minFilter = THREE.LinearMipmapLinearFilter
  t.magFilter = THREE.LinearFilter
  t.anisotropy = maxAniso
  t.wrapS = t.wrapT = d.tile ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping
  // planar uv (0..1 over 40 mm, origin at 0.5) → this texture's span about the same origin
  const rep = UV_SPAN / d.span
  t.repeat.set(rep, rep)
  t.offset.set(0.5 - 0.5 * rep, 0.5 - 0.5 * rep)
  t.needsUpdate = true
  return t
}

let started: Promise<Record<FinishId, FinishMaps>> | null = null

/** Generate every finish once (idempotent). `onEach` fires as each one arrives. */
export function loadFinishes(maxAniso: number, onEach: (n: number, total: number) => void) {
  if (started) return started
  started = new Promise((resolve) => {
    // fan out over a few workers; the heavy 2048² finishes go first
    const nw = Math.max(1, Math.min(4, (navigator.hardwareConcurrency || 4) - 1))
    const workers = Array.from({ length: nw }, () => new Worker(new URL('./finishes.worker.ts', import.meta.url), { type: 'module' }))
    const out = {} as Record<FinishId, FinishMaps>
    let n = 0
    const onmessage = (ev: MessageEvent<FinishData>) => {
      const d = ev.data
      out[d.id] = {
        id: d.id,
        normal: tex(d, d.normal, maxAniso),
        rough: tex(d, d.rough, maxAniso),
        aniso: d.aniso ? tex(d, d.aniso, maxAniso) : null,
      }
      n++
      onEach(n, FINISH_IDS.length)
      if (n === FINISH_IDS.length) { workers.forEach((w) => w.terminate()); resolve(out) }
    }
    workers.forEach((w, i) => {
      w.onmessage = onmessage
      w.postMessage({ ids: FINISH_IDS.filter((_, k) => k % nw === i) })
    })
  })
  return started
}
