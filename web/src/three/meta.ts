/**
 * Runtime metadata published by the part builders (spec/meta/*.json), fetched at load so that
 * late-arriving files just work. The Vite plugin in scripts/metaPlugin.ts serves /meta/index.json
 * (which files exist) and /meta/<name>.json (G-02: /meta/g02/<name>.json); nothing is requested
 * unless it is listed.
 */
import { CALIBRE } from '@/calibre'
import type { Frame } from '@/data/registry'

export type XY = [number, number]

export interface Movement {
  arbors: Record<string, { xy?: XY; axis?: string; y?: number; z?: number }>
  gears: Record<string, { arbor: string; z: number; m?: number; zRange: [number, number]; pinion?: boolean }>
  zLevels: Record<string, number | [number, number]>
  balanceAmplitudeDeg: number
  beatsPerHour: number
  stem: { crownPull: number }
  /** G-02 only (spec/movement.g02.json) */
  cage?: { scale: number; escapeXY: XY; palletXY: XY; balanceXY?: XY; envelopeRadius?: number; zLevels: Record<string, number | [number, number]> }
  keepOut?: Record<string, { center?: XY }>
}

/** The movement spec of the calibre on this page. */
export const MOVEMENT = CALIBRE.movement as Movement

/**
 * G-02 tourbillon geometry, from spec/meta/g02/cage.json (or the fallback computed from
 * spec/movement.g02.json). In-cage XY are in the cage frame: origin on the cage axis, axes parallel
 * to the movement frame at cage angle 0. The escapement constants (fork, engagement, impulse
 * radius, escape phase, hairspring) live in `Meta.escapement`, as for G-01.
 */
export interface CageMeta {
  cageXY: XY
  scale: number
  escapeXY: XY
  palletXY: XY
  /** clocking of the fixed wheel's teeth (a tooth on this angle, movement frame) */
  fixedWheelPhaseDeg: number
  /** clocking of the cage wheel's teeth in the cage frame (a tooth on this angle at θc = 0) */
  cageWheelPhaseDeg: number
  /** per-part frame overrides */
  parts: Record<string, { frame: Frame; arbor: string | null }>
  /** true once spec/meta/g02/cage.json has been read */
  published: boolean
}

export interface EscapementMeta {
  forkHalfAngleDeg: number
  engageHalfAngleDeg: number
  impulseRadius: number
  escapePhaseDeg: number
  hairspring: { colletRadius: number; outerRadius: number; z: number; studAngleDeg: number; turns: number }
}

export interface PartTransform {
  /** movement mm offset relative to the authored (wind) position */
  offset: [number, number, number]
  /** rotation about movement Z (deg) around `pivot` (movement XY) */
  rotZDeg: number
  pivot: XY
}

export interface KeylessMeta {
  windingPinionTeeth: number
  slidingPinionTeeth: number
  /** per-part transform in each state, relative to how the GLB is authored */
  states: Record<string, { wind: PartTransform; set: PartTransform }>
}

export interface ClickMeta {
  pivot: XY | null
  /** click lift per ratchet tooth, degrees (sign: + = about movement +Z) */
  liftDeg: number
}

export interface Meta {
  escapement: EscapementMeta
  keyless: KeylessMeta
  click: ClickMeta
  /** arbor overrides published in meta (e.g. gears.json moving an arbor) */
  arbors: Record<string, XY>
  /** G-02 only: the tourbillon cage */
  cage: CageMeta | null
  sources: string[]
}

/** G-01's published spec/meta/escapement.json: the G-02 fallback scales these (angles unchanged). */
const G01_ESCAPEMENT: EscapementMeta = {
  forkHalfAngleDeg: 8, engageHalfAngleDeg: 30, impulseRadius: 0.9, escapePhaseDeg: -2.1626,
  hairspring: { colletRadius: 0.42, outerRadius: 2.95, z: -3.3, studAngleDeg: 50, turns: 13 },
}

/**
 * The G-02 fallback, from spec/movement.g02.json and G-01's escapement meta: the G-01 escapement
 * scaled by `cage.scale` about the balance arbor. The fixed wheel is clocked so θc = 0 at t = 0.
 */
export function cageFallback(mv: Movement, g01: EscapementMeta): { cage: CageMeta; escapement: EscapementMeta } {
  const c = mv.cage!
  const k = c.scale
  const cageXY = (mv.arbors.cage?.xy ?? mv.keepOut?.cageSwing?.center ?? mv.arbors.balance.xy) as XY
  const zf = mv.gears.fixedWheel?.z ?? 70, zp = mv.gears.escapePinion?.z ?? 7
  const al = Math.atan2(c.escapeXY[1], c.escapeXY[0])
  const phi = al + (al + Math.PI + Math.PI / zp - g01.escapePhaseDeg * Math.PI / 180) * zp / zf
  const hz = c.zLevels.hairspring
  return {
    cage: {
      cageXY: [cageXY[0], cageXY[1]], scale: k, escapeXY: [c.escapeXY[0], c.escapeXY[1]], palletXY: [c.palletXY[0], c.palletXY[1]],
      fixedWheelPhaseDeg: phi * 180 / Math.PI, cageWheelPhaseDeg: 0, parts: {}, published: false,
    },
    escapement: {
      forkHalfAngleDeg: g01.forkHalfAngleDeg, engageHalfAngleDeg: g01.engageHalfAngleDeg,
      impulseRadius: +(g01.impulseRadius * k).toFixed(4), escapePhaseDeg: g01.escapePhaseDeg,
      hairspring: {
        colletRadius: +(g01.hairspring.colletRadius * k).toFixed(4), outerRadius: +(g01.hairspring.outerRadius * k).toFixed(4),
        z: typeof hz === 'number' ? hz : (hz[0] + hz[1]) / 2, studAngleDeg: g01.hairspring.studAngleDeg, turns: g01.hairspring.turns,
      },
    },
  }
}

const FRAMES = new Set<Frame>(['movement', 'cage', 'cage-arbor'])

/** spec/meta/g02/cage.json over the fallback (see the contract in spec/G02.md / the task brief). */
function parseCage(j: Record<string, unknown>, cage: CageMeta, esc: EscapementMeta) {
  if (isXY(j.cageXY)) cage.cageXY = [j.cageXY[0], j.cageXY[1]]
  cage.scale = num(j.scale, cage.scale)
  if (isXY(j.escapeXY)) cage.escapeXY = [j.escapeXY[0], j.escapeXY[1]]
  if (isXY(j.palletXY)) cage.palletXY = [j.palletXY[0], j.palletXY[1]]
  cage.fixedWheelPhaseDeg = num(j.fixedWheelPhaseDeg, cage.fixedWheelPhaseDeg)
  cage.cageWheelPhaseDeg = num(j.cageWheelPhaseDeg, cage.cageWheelPhaseDeg)
  esc.escapePhaseDeg = num(j.escapePhaseDeg, esc.escapePhaseDeg)
  esc.forkHalfAngleDeg = num(j.forkHalfAngleDeg, esc.forkHalfAngleDeg)
  esc.engageHalfAngleDeg = num(j.engageHalfAngleDeg, esc.engageHalfAngleDeg)
  esc.impulseRadius = num(j.impulseRadius, esc.impulseRadius)
  const h = (j.hairspring ?? {}) as Record<string, unknown>
  esc.hairspring = {
    colletRadius: num(h.colletRadius, esc.hairspring.colletRadius),
    outerRadius: num(h.outerRadius, esc.hairspring.outerRadius),
    z: num(h.z, esc.hairspring.z),
    studAngleDeg: num(h.studAngleDeg, esc.hairspring.studAngleDeg),
    turns: num(h.turns, esc.hairspring.turns),
  }
  const parts = (j.parts ?? {}) as Record<string, unknown>
  for (const [id, v] of Object.entries(parts)) {
    const o = (v ?? {}) as Record<string, unknown>
    if (typeof o.frame === 'string' && FRAMES.has(o.frame as Frame))
      cage.parts[id] = { frame: o.frame as Frame, arbor: typeof o.arbor === 'string' ? o.arbor : null }
  }
  cage.published = true
}

export const defaultMeta = (): Meta => {
  const m = defaultMetaG01()
  if (MOVEMENT.cage) applyCageFallback(m, G01_ESCAPEMENT)
  return m
}

/** G-02: the escapement becomes the scaled in-cage one, and the cage axis becomes an arbor. */
function applyCageFallback(m: Meta, g01: EscapementMeta) {
  const f = cageFallback(MOVEMENT, g01)
  m.cage = f.cage
  m.escapement = f.escapement
  m.arbors.cage = f.cage.cageXY
}

const defaultMetaG01 = (): Meta => ({
  escapement: {
    forkHalfAngleDeg: 8,
    engageHalfAngleDeg: 25,
    impulseRadius: 0.9,
    escapePhaseDeg: 0,
    hairspring: { colletRadius: 0.55, outerRadius: 3.0, z: -3.3, studAngleDeg: 200, turns: 11 },
  },
  keyless: {
    windingPinionTeeth: 14,
    slidingPinionTeeth: 14,
    states: {
      // authored in the wind state; pulling the crown moves the stem, crown and sliding pinion
      crown: { wind: tr(), set: tr([MOVEMENT.stem.crownPull, 0, 0]) },
      stem: { wind: tr(), set: tr([MOVEMENT.stem.crownPull, 0, 0]) },
      sliding_pinion: { wind: tr(), set: tr([-0.8, 0, 0]) },
    },
  },
  click: { pivot: null, liftDeg: 4 },
  arbors: {},
  cage: null,
  sources: [],
})

function tr(offset: [number, number, number] = [0, 0, 0], rotZDeg = 0, pivot: XY = [0, 0]): PartTransform {
  return { offset, rotZDeg, pivot }
}

const num = (v: unknown, d: number) => (typeof v === 'number' && Number.isFinite(v) ? v : d)
const isXY = (v: unknown): v is XY => Array.isArray(v) && v.length >= 2 && v.every((n) => typeof n === 'number')
const vec3 = (v: unknown): [number, number, number] | null => {
  if (Array.isArray(v) && v.length >= 2 && v.every((n) => typeof n === 'number')) return [v[0], v[1], v[2] ?? 0]
  if (v && typeof v === 'object') {
    const o = v as Record<string, unknown>
    if (typeof o.x === 'number' || typeof o.dx === 'number')
      return [num(o.x ?? o.dx, 0), num(o.y ?? o.dy, 0), num(o.z ?? o.dz, 0)]
  }
  return null
}

/** Accepts the likely shapes of a per-state transform: {offset|translate|position|dx..., rotZDeg|rotDeg|angleDeg, pivot} */
function parseTransform(v: unknown, base?: PartTransform): PartTransform | null {
  if (!v || typeof v !== 'object') return null
  const o = v as Record<string, unknown>
  const off = vec3(o.offset) ?? vec3(o.translate) ?? vec3(o.translation) ?? vec3(o.delta) ?? vec3(o.position) ?? vec3(o)
  // only rotations about movement Z are state transforms; stem-axis spin is the simulation's
  const rot = o.axis && o.axis !== 'z' ? 0 : num(o.rotZDeg ?? o.rotDeg ?? o.angleDeg ?? o.rotationDeg ?? o.rotZ ?? o.rotation, NaN)
  const pivot = isXY(o.pivot) ? (o.pivot as XY) : isXY(o.pivotXY) ? (o.pivotXY as XY) : base?.pivot ?? [0, 0]
  return { offset: off ?? [0, 0, 0], rotZDeg: Number.isFinite(rot) ? rot : 0, pivot }
}

function parseKeyless(j: Record<string, unknown>, into: KeylessMeta) {
  const teeth = (j.teeth ?? {}) as Record<string, unknown>
  const spin = (j.spin ?? {}) as Record<string, Record<string, unknown> | undefined>
  into.windingPinionTeeth = num(j.windingPinionTeeth ?? teeth.windingPinion ?? spin.windingPinion?.teeth, into.windingPinionTeeth)
  into.slidingPinionTeeth = num(j.slidingPinionTeeth ?? teeth.slidingPinion ?? spin.slidingPinion?.crownTeeth, into.slidingPinionTeeth)
  // shape A: { parts: { name: { wind, set } } } or { name: { wind, set } }
  const parts = (j.parts ?? j.transforms ?? j.states ?? j) as Record<string, unknown>
  const found: KeylessMeta['states'] = {}
  for (const [name, v] of Object.entries(parts)) {
    if (!v || typeof v !== 'object') continue
    const o = v as Record<string, unknown>
    if (o.wind && o.set) {
      const w = parseTransform(o.wind)
      const s = parseTransform(o.set, w ?? undefined)
      if (w && s) found[name] = { wind: w, set: s }
    }
  }
  // shape B: { wind: { name: T }, set: { name: T } }
  const W = (j.wind ?? (j.states as Record<string, unknown> | undefined)?.wind) as Record<string, unknown> | undefined
  const S = (j.set ?? (j.states as Record<string, unknown> | undefined)?.set) as Record<string, unknown> | undefined
  if (W && S && typeof W === 'object' && typeof S === 'object') {
    for (const name of Object.keys(S)) {
      const w = parseTransform(W[name]) ?? tr()
      const s = parseTransform(S[name], w)
      if (s) found[name] = { wind: w, set: s }
    }
  }
  if (Object.keys(found).length) {
    // transforms are applied relative to the authored (wind) pose
    for (const [k, v] of Object.entries(found)) {
      const rel = (t: PartTransform): PartTransform => ({
        offset: [t.offset[0] - v.wind.offset[0], t.offset[1] - v.wind.offset[1], t.offset[2] - v.wind.offset[2]],
        rotZDeg: t.rotZDeg - v.wind.rotZDeg,
        pivot: t.pivot,
      })
      into.states[k] = { wind: rel(v.wind), set: rel(v.set) }
    }
  }
}

let metaPromise: Promise<Meta> | null = null

/** Fetches whatever meta exists. Never throws, never requests a file that is not listed. */
export function loadMeta(): Promise<Meta> {
  if (metaPromise) return metaPromise
  metaPromise = (async () => {
    const meta = defaultMeta()
    let list: string[] = []
    try {
      const r = await fetch('/meta/index.json', { cache: 'no-store' })
      if (r.ok && (r.headers.get('content-type') ?? '').includes('json')) list = (await r.json()).files ?? []
    } catch { /* no meta server: defaults */ }
    const get = async (name: string) => {
      if (!list.includes(name)) return null
      try {
        const r = await fetch(`/meta/${name}`, { cache: 'no-store' })
        return r.ok ? ((await r.json()) as Record<string, unknown>) : null
      } catch { return null }
    }
    const [esc, key, gears, structure, power] = await Promise.all(
      ['escapement.json', 'keyless.json', 'gears.json', 'structure.json', 'power.json'].map(get))
    if (esc) {
      const e = meta.escapement
      e.forkHalfAngleDeg = num(esc.forkHalfAngleDeg, e.forkHalfAngleDeg)
      e.engageHalfAngleDeg = num(esc.engageHalfAngleDeg, e.engageHalfAngleDeg)
      e.impulseRadius = num(esc.impulseRadius, e.impulseRadius)
      e.escapePhaseDeg = num(esc.escapePhaseDeg, e.escapePhaseDeg)
      const h = (esc.hairspring ?? {}) as Record<string, unknown>
      e.hairspring = {
        colletRadius: num(h.colletRadius, e.hairspring.colletRadius),
        outerRadius: num(h.outerRadius, e.hairspring.outerRadius),
        z: num(h.z, e.hairspring.z),
        studAngleDeg: num(h.studAngleDeg, e.hairspring.studAngleDeg),
        turns: num(h.turns, e.hairspring.turns),
      }
      meta.sources.push('escapement.json')
    }
    if (key) { parseKeyless(key, meta.keyless); meta.sources.push('keyless.json') }
    if (structure) meta.sources.push('structure.json')
    for (const g of [gears, structure, power]) {
      if (!g) continue
      const arb = (g.arbors ?? g.arborOverrides) as Record<string, unknown> | undefined
      if (arb) for (const [k, v] of Object.entries(arb)) {
        const xy = isXY(v) ? v : isXY((v as Record<string, unknown>)?.xy) ? ((v as Record<string, unknown>).xy as XY) : null
        if (xy) meta.arbors[k] = [xy[0], xy[1]]
      }
      const click = (g.click ?? null) as Record<string, unknown> | null
      if (click) {
        const p = click.pivot ?? click.pivotXY ?? click.screw
        if (isXY(p)) meta.click.pivot = [p[0], p[1]]
        meta.click.liftDeg = num(click.liftDeg, meta.click.liftDeg)
        // lift = the rotation that carries the nose radially away from the ratchet (≈ one tooth height)
        const nd = num(click.noseDeg, NaN), nr = num(click.noseR, NaN)
        if (meta.click.pivot && Number.isFinite(nd) && Number.isFinite(nr) && click.liftDeg === undefined) {
          const C = arborXY('barrel', meta), P = meta.click.pivot
          const N = [C[0] + nr * Math.cos(nd * Math.PI / 180), C[1] + nr * Math.sin(nd * Math.PI / 180)]
          const arm = [N[0] - P[0], N[1] - P[1]]
          const vel = [-arm[1], arm[0]] // nose motion for a + rotation
          const out = [N[0] - C[0], N[1] - C[1]]
          const sign = vel[0] * out[0] + vel[1] * out[1] >= 0 ? 1 : -1
          const toothH = 0.45 // ratchet m 0.2
          meta.click.liftDeg = sign * Math.atan2(toothH, Math.hypot(arm[0], arm[1])) * 180 / Math.PI
        }
      }
    }
    if (gears) meta.sources.push('gears.json')
    if (MOVEMENT.cage) {
      // G-02: G-01's published escapement, scaled into the cage, then the cage meta over it
      applyCageFallback(meta, esc ? { ...meta.escapement } : G01_ESCAPEMENT)
      const cage = await get('g02/cage.json')
      if (cage) {
        parseCage(cage, meta.cage!, meta.escapement)
        meta.arbors.cage = meta.cage!.cageXY
        meta.sources.push('g02/cage.json')
      } else {
        // no cage.json yet: take the stud and cage-wheel clocking from the cage part's own sidecar
        try {
          const idx = await fetch('/parts/index.json', { cache: 'no-store' })
          const files: string[] = idx.ok ? ((await idx.json()).files ?? []) : []
          if (files.includes('g02/tourbillon_cage')) {
            const r = await fetch('/parts/g02/tourbillon_cage.json', { cache: 'no-store' })
            const m = (r.ok ? ((await r.json()).meta ?? {}) : {}) as Record<string, unknown>
            const h = meta.escapement.hairspring
            h.studAngleDeg = num(m.studAngleDeg, h.studAngleDeg)
            const cw = (m.cageWheel ?? {}) as Record<string, unknown>
            meta.cage!.cageWheelPhaseDeg = num(cw.phaseDeg, meta.cage!.cageWheelPhaseDeg)
            meta.sources.push('parts/g02/tourbillon_cage.json')
          }
        } catch { /* keep the fallback */ }
      }
    }
    return meta
  })()
  return metaPromise
}

export function arborXY(name: string, meta?: Meta): XY {
  const o = meta?.arbors[name]
  if (o) return o
  const a = MOVEMENT.arbors[name]
  return (a?.xy ?? [0, 0]) as XY
}
