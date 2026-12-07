/**
 * Runtime metadata published by the part builders (spec/meta/*.json), fetched at load so that
 * late-arriving files just work. The Vite plugin in scripts/metaPlugin.ts serves /meta/index.json
 * (which files exist) and /meta/<name>.json; nothing is requested unless it is listed.
 */
import movementJson from '@spec/movement.json'

export type XY = [number, number]

export interface Movement {
  arbors: Record<string, { xy?: XY; axis?: string; y?: number; z?: number }>
  gears: Record<string, { arbor: string; z: number; m?: number; zRange: [number, number]; pinion?: boolean }>
  zLevels: Record<string, number | [number, number]>
  balanceAmplitudeDeg: number
  beatsPerHour: number
  stem: { crownPull: number }
}

export const MOVEMENT = movementJson as unknown as Movement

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
  sources: string[]
}

export const defaultMeta = (): Meta => ({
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
