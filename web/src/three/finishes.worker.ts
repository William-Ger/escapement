/**
 * Generates the horological finishing maps off the main thread. Each finish is a set of RGBA8
 * maps on the planar UVs (texel (i, j) ↔ movement-local mm x, y; row 0 = −y edge, flipY false):
 *   aniso  — RG = anisotropy direction (tangent space, +u = +x, +v = +y), B = strength.
 *            The direction is ACROSS the grooves: that is the direction a brushed surface
 *            smears a highlight.
 *   normal — tangent-space normal from a height field (mm).
 *   rough  — G = roughness multiplier (three reads .g), 0..1 → ×(0.5..1.5) via 128 = ×1.
 */
import type { FinishId, FinishData } from './finishes'

const ctx = self as unknown as {
  onmessage: ((ev: MessageEvent<{ ids: FinishId[] }>) => void) | null
  postMessage(d: unknown, transfer: Transferable[]): void
}

// ------------------------------------------------------------------ noise helpers
function hash2(x: number, y: number) {
  let h = (x * 374761393 + y * 668265263) | 0
  h = Math.imul(h ^ (h >>> 13), 1274126177)
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296
}
function hash1(x: number) { return hash2(x, 91731) }
function vnoise(x: number, y: number) {
  const xi = Math.floor(x), yi = Math.floor(y)
  const xf = x - xi, yf = y - yi
  const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf)
  const a = hash2(xi, yi), b = hash2(xi + 1, yi), c = hash2(xi, yi + 1), d = hash2(xi + 1, yi + 1)
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v
}
function fbm(x: number, y: number, oct = 4) {
  let s = 0, a = 0.5, f = 1
  for (let i = 0; i < oct; i++) { s += a * vnoise(x * f, y * f); f *= 2.03; a *= 0.5 }
  return s
}
/** periodic value noise (period p cells) so tiles wrap */
function pnoise(x: number, y: number, p: number) {
  const xi = Math.floor(x), yi = Math.floor(y)
  const xf = x - xi, yf = y - yi
  const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf)
  const m = (n: number) => ((n % p) + p) % p
  const a = hash2(m(xi), m(yi)), b = hash2(m(xi + 1), m(yi)), c = hash2(m(xi), m(yi + 1)), d = hash2(m(xi + 1), m(yi + 1))
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v
}
function pfbm(x: number, y: number, p: number, oct = 4) {
  let s = 0, a = 0.5, f = 1
  for (let i = 0; i < oct; i++) { s += a * pnoise(x * f, y * f, p * f); f *= 2; a *= 0.5 }
  return s
}

const hyp = (x: number, y: number) => Math.sqrt(x * x + y * y)
const clamp = (v: number, a = 0, b = 1) => (v < a ? a : v > b ? b : v)
const b8 = (v: number) => Math.round(clamp(v) * 255)

interface Field {
  N: number
  span: number
  tile: boolean
  height: Float32Array
  /** across-groove direction (unit) and strength; null for isotropic finishes */
  dir: Float32Array | null
  rough: Float32Array
}

function newField(N: number, span: number, tile: boolean, aniso: boolean): Field {
  return {
    N, span, tile,
    height: new Float32Array(N * N),
    dir: aniso ? new Float32Array(N * N * 3) : null,
    rough: new Float32Array(N * N).fill(1),
  }
}

/** iterate texels with their movement-local mm coordinates */
function each(f: Field, fn: (k: number, x: number, y: number) => void) {
  const { N, span } = f
  const s = span / N
  for (let j = 0; j < N; j++) {
    const y = (j + 0.5) * s - span / 2
    for (let i = 0; i < N; i++) fn(j * N + i, (i + 0.5) * s - span / 2, y)
  }
}

function pack(id: FinishId, f: Field, normalStrength: number): FinishData {
  const { N, span, tile } = f
  const px = span / N
  const normal = new Uint8Array(N * N * 4)
  const rough = new Uint8Array(N * N * 4)
  const aniso = f.dir ? new Uint8Array(N * N * 4) : null
  const H = f.height
  for (let j = 0; j < N; j++) {
    for (let i = 0; i < N; i++) {
      const k = j * N + i
      const il = tile ? (i - 1 + N) % N : Math.max(0, i - 1), ir = tile ? (i + 1) % N : Math.min(N - 1, i + 1)
      const jd = tile ? (j - 1 + N) % N : Math.max(0, j - 1), ju = tile ? (j + 1) % N : Math.min(N - 1, j + 1)
      const dx = (H[j * N + ir] - H[j * N + il]) / ((ir - il + (tile && ir < il ? N : 0)) * px || px)
      const dy = (H[ju * N + i] - H[jd * N + i]) / ((ju - jd + (tile && ju < jd ? N : 0)) * px || px)
      let nx = -dx * normalStrength, ny = -dy * normalStrength
      const l = Math.sqrt(nx * nx + ny * ny + 1)
      nx /= l; ny /= l
      const nz = 1 / l
      normal[k * 4] = b8(nx * 0.5 + 0.5); normal[k * 4 + 1] = b8(ny * 0.5 + 0.5); normal[k * 4 + 2] = b8(nz * 0.5 + 0.5); normal[k * 4 + 3] = 255
      const r = b8(f.rough[k] * 0.5)
      rough[k * 4] = r; rough[k * 4 + 1] = r; rough[k * 4 + 2] = r; rough[k * 4 + 3] = 255
      if (aniso && f.dir) {
        aniso[k * 4] = b8(f.dir[k * 3] * 0.5 + 0.5)
        aniso[k * 4 + 1] = b8(f.dir[k * 3 + 1] * 0.5 + 0.5)
        aniso[k * 4 + 2] = b8(f.dir[k * 3 + 2])
        aniso[k * 4 + 3] = 255
      }
    }
  }
  return { id, size: N, span, tile, normal, rough, aniso }
}

function setDir(f: Field, k: number, dx: number, dy: number, s: number) {
  const l = hyp(dx, dy) || 1
  f.dir![k * 3] = dx / l; f.dir![k * 3 + 1] = dy / l; f.dir![k * 3 + 2] = s
}

// ------------------------------------------------------------------ finishes
/** Côtes de Genève: parallel bands, each swept by a spinning cup whose marks are arcs across the band. */
function geneva(): FinishData {
  const f = newField(2048, 40, false, true)
  const w = 2.5 // band width, mm
  const R = 2.1 // tool radius
  const ang = 18 * Math.PI / 180 // band direction (from +x)
  const ax = Math.cos(ang), ay = Math.sin(ang) // along
  const cx = -ay, cy = ax // across
  each(f, (k, x, y) => {
    const across = x * cx + y * cy
    const along = x * ax + y * ay
    const b = Math.floor(across / w + 0.5)
    const u = across - b * w // −w/2..w/2
    const ds = Math.sqrt(Math.max(0, R * R - u * u))
    // across-groove direction = towards the cup centre (behind, along the band)
    const tA = u, tS = ds
    setDir(f, k, tA * cx + tS * ax, tA * cy + tS * ay, 0.9)
    // fine arc scratches: concentric about the cup centre at along − ds; the cup steps 0.04 mm
    const rr = hyp(u, ds)
    const scratch = hash1(Math.floor((along - ds) / 0.035) * 7 + b * 131) * 0.6 + hash1(Math.floor(rr / 0.02) + b * 17) * 0.4
    // slight dish across each band and a soft ridge where bands meet
    const e = (2 * u) / w
    f.height[k] = -0.01 * (1 - e * e) + (scratch - 0.5) * 0.00015
    f.rough[k] = 0.85 + 0.35 * scratch + 0.1 * (fbm(x * 3, y * 3, 3) - 0.5)
  })
  return pack('geneva', f, 1)
}

/** Perlage: overlapping spots, each grained concentrically by a spinning peg; later spots overlap earlier ones. */
function perlage(): FinishData {
  const f = newField(2048, 40, false, true)
  const r = 0.78 // spot radius (1.56 mm)
  const p = 0.95 // pitch
  each(f, (k, x, y) => {
    const gi = Math.floor(x / p), gj = Math.floor(y / p)
    let best = -1, bx = 0, by = 0, bd = 0
    for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) {
      const i = gi + di, j = gj + dj
      // rows offset by half a pitch, tiny placement jitter like hand work
      const sx = (i + 0.5 + (j & 1 ? 0.5 : 0)) * p + (hash2(i, j) - 0.5) * 0.03
      const sy = (j + 0.5) * p + (hash2(j, i) - 0.5) * 0.03
      const d = hyp(x - sx, y - sy)
      if (d < r) {
        const order = j * 100000 + i // raster order: last laid spot on top
        if (order > best) { best = order; bx = sx; by = sy; bd = d }
      }
    }
    if (best < 0) { setDir(f, k, 1, 0, 0); f.height[k] = 0; f.rough[k] = 1.1; return }
    const t = bd / r
    setDir(f, k, x - bx, y - by, 0.85 * Math.min(1, t * 6))
    const ring = hash1(Math.floor(bd / 0.018) + (best % 997) * 53)
    // each spot is a shallow dish with a crisp rim
    f.height[k] = -0.008 * (1 - t * t) + (ring - 0.5) * 0.00015
    f.rough[k] = 0.7 + 0.45 * ring + 0.3 * t * t
  })
  return pack('perlage', f, 1)
}

/** Snailing (escargot): circular graining crossed by many interlaced spiral arcs about the arbor. */
function snailing(): FinishData {
  const f = newField(2048, 18, false, true)
  each(f, (k, x, y) => {
    const r = hyp(x, y)
    const th = Math.atan2(y, x)
    // snailing reads as a swirl: the grooves are a tight spiral, so the across-groove direction
    // is radial turned by a constant pitch angle (no per-arm modulation: mips averaged that into
    // zigzag bands). Fine arcs in height/roughness give the cut texture.
    const lean = 0.16
    const rx = Math.cos(th + lean), ry = Math.sin(th + lean)
    setDir(f, k, rx, ry, 0.9 * clamp(r / 0.8))
    const ring = hash1(Math.floor((r + 0.35 * th / (2 * Math.PI)) / 0.014) * 3)
    f.height[k] = (ring - 0.5) * 0.0003
    f.rough[k] = 0.85 + 0.25 * ring
  })
  return pack('snailing', f, 1)
}

/** Circular graining: concentric grooves (wheels). Across-groove = radial. */
function circular(): FinishData {
  const f = newField(2048, 18, false, true)
  each(f, (k, x, y) => {
    const r = hyp(x, y)
    setDir(f, k, x, y, 0.95 * clamp(r / 0.4))
    const g = hash1(Math.floor(r / 0.012)) * 0.7 + hash1(Math.floor(r / 0.05) + 999) * 0.3
    f.height[k] = (g - 0.5) * 0.00035
    f.rough[k] = 0.8 + 0.4 * g + 0.08 * (vnoise(x * 4, y * 4) - 0.5)
  })
  return pack('circular', f, 1)
}

/** Sunburst: radial grooves (crown wheel). Across-groove = tangential. */
function sunburst(): FinishData {
  const f = newField(2048, 18, false, true)
  each(f, (k, x, y) => {
    const r = hyp(x, y)
    const th = Math.atan2(y, x)
    setDir(f, k, -Math.sin(th), Math.cos(th), 0.95 * clamp(r / 0.5))
    const g = hash1(Math.floor((th / (2 * Math.PI) + 0.5) * 2400)) * 0.7 + 0.3 * vnoise(r * 2, th * 40)
    f.height[k] = (g - 0.5) * 0.00035
    f.rough[k] = 0.8 + 0.4 * g
  })
  return pack('sunburst', f, 1)
}

/** Straight brushing (case flanks / lugs), grooves along +y; tiles. */
function brushed(): FinishData {
  const N = 1024, P = 6
  const f = newField(N, P, true, true)
  each(f, (k, x) => {
    const i = k % N
    const col = (i / N) * 512
    const g = pnoise(col, 0.5, 512) * 0.6 + pnoise(col * 0.25, 7.5, 128) * 0.4
    setDir(f, k, 1, 0, 0.9)
    f.height[k] = (g - 0.5) * 0.0006
    f.rough[k] = 0.75 + 0.5 * g + 0.0 * x
  })
  return pack('brushed', f, 1)
}

/** Dial: fine eggshell grain, isotropic; tiles. */
function dialGrain(): FinishData {
  const N = 1024, P = 4
  const f = newField(N, P, true, false)
  each(f, (k) => {
    const i = k % N, j = Math.floor(k / N)
    const u = (i / N) * 96, v = (j / N) * 96
    const n = pfbm(u, v, 96, 3)
    const n2 = pfbm(u * 0.125, v * 0.125, 12, 3)
    f.height[k] = (n - 0.5) * 0.0012 + (n2 - 0.5) * 0.0015
    f.rough[k] = 0.85 + 0.3 * n2
  })
  return pack('dial', f, 1)
}

/** Leather: pebbled grain from a periodic cellular field; tiles. */
function leather(): FinishData {
  const N = 1024, P = 12
  const f = newField(N, P, true, false)
  const cells = 30
  const pts: [number, number][] = []
  for (let j = 0; j < cells; j++) for (let i = 0; i < cells; i++) pts.push([(i + hash2(i, j)) / cells, (j + hash2(j + 50, i)) / cells])
  each(f, (k) => {
    const i = k % N, j = Math.floor(k / N)
    const u = i / N, v = j / N
    const ci = Math.floor(u * cells), cj = Math.floor(v * cells)
    let d1 = 9, d2 = 9
    for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) {
      const ii = (ci + di + cells) % cells, jj = (cj + dj + cells) % cells
      const p = pts[jj * cells + ii]
      let dx = p[0] - u, dy = p[1] - v
      dx -= Math.round(dx); dy -= Math.round(dy)
      const d = hyp(dx, dy) * cells
      if (d < d1) { d2 = d1; d1 = d } else if (d < d2) d2 = d
    }
    const crease = clamp((d2 - d1) * 2.2)
    const fine = pfbm(u * 160, v * 160, 160, 2)
    f.height[k] = crease * 0.03 + (fine - 0.5) * 0.004
    f.rough[k] = 0.9 + 0.25 * (1 - crease) + 0.1 * fine
  })
  return pack('leather', f, 1)
}

const GEN: Record<FinishId, () => FinishData> = {
  geneva, perlage, snailing, circular, sunburst, brushed, dial: dialGrain, leather,
}

ctx.onmessage = (ev: MessageEvent<{ ids: FinishId[] }>) => {
  for (const id of ev.data.ids) {
    const d = GEN[id]()
    const transfer = [d.normal.buffer, d.rough.buffer, ...(d.aniso ? [d.aniso.buffer] : [])] as ArrayBuffer[]
    ctx.postMessage(d, transfer)
  }
}
