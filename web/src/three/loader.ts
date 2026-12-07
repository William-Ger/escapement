/**
 * Loads every PartDef GLB that exists (per /parts/index.json, so nothing missing is requested),
 * replaces slot materials, regenerates the planar UVs from positions, and builds the hierarchy:
 *
 *   root   (explode offset, keyless state transform, click flick)       one per part
 *   └ carrier (G-02 cage parts only: at the cage axis, turned by θc)
 *     └ pivot (at the arbor / stem axis; carries the sim angle)
 *       └ inner (stem parts only: undoes the stem-axis offset)
 *         └ meshes
 *
 * Cage parts (frame 'cage') sit in the carrier as authored (cage frame, origin on the cage axis);
 * cage-arbor parts (escape wheel, pallet fork, balance, hairspring) put their pivot at their arbor's
 * cage-frame XY, so their world angle is θc + their own (cage-frame) angle. A part's `box` and
 * `axis` are measured in `space` (the carrier for carried parts, else the root), which is
 * invariant under the cage's turning.
 *
 * Files: `def.file` if the parts index lists it, else `def.fallbackFile` (G-02 parts re-made in
 * /parts/g02/ fall back to the G-01 file until theirs exists).
 *
 * World units are millimetres; three position = movement (x, z, −y).
 */
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { PARTS, type Frame, type PartDef } from '@/data/parts'
import { makeMaterial, springMaterial } from './materials'
import { arborXY, MOVEMENT, type Meta, type XY } from './meta'
import { Hairspring, Mainspring } from './springs'

export const STEM_Z = -2.6

export interface PartNode {
  def: PartDef
  root: THREE.Group
  /** G-02 cage parts: the group at the cage axis that the rig turns by θc */
  carrier: THREE.Group | null
  /** the frame `box` and `axis` are measured in: the carrier for carried parts, else the root */
  space: THREE.Object3D
  pivot: THREE.Group
  meshes: THREE.Mesh[]
  materials: THREE.Material[]
  /** bounding box in root space (three coords) */
  box: THREE.Box3
  /** order in which parts peel off when their group explodes (0 = first) */
  stagger: number
  /** damped 0..1: how far this part is out of focus */
  unfocus: number
  /** arbor position in three coords (pivot position, in `space`) */
  axis: THREE.Vector3
  /** the GLB actually loaded (null for procedural parts) */
  file: string | null
}

export interface LoadResult {
  parts: PartNode[]
  byId: Map<string, PartNode>
  hairspring: Hairspring
  mainspring: Mainspring
  missing: string[]
  /** G-02 ids loaded from the G-01 file because their own is not there yet */
  fellBack: string[]
}

/** Where a part lives (G-02 cage meta overrides the registry default). */
export function frameOf(def: PartDef, meta: Meta): { frame: Frame; arbor: string | null } {
  if (!meta.cage) return { frame: 'movement', arbor: null }
  const o = meta.cage.parts[def.id]
  const m = def.motion
  const defArbor = m.type === 'arbor' || m.type === 'hand' ? m.arbor : m.type === 'procedural' && m.kind === 'hairspring' ? 'balance' : null
  const frame = o?.frame ?? def.frame ?? 'movement'
  return { frame, arbor: o?.arbor ?? defArbor }
}

/** Cage-frame XY of an in-cage arbor. */
export function cageArborXY(arbor: string | null, meta: Meta): XY {
  const c = meta.cage!
  if (arbor === 'escape') return c.escapeXY
  if (arbor === 'pallet') return c.palletXY
  return [0, 0] // balance: on the cage axis
}

/** movement → three */
export const m2t = (x: number, y: number, z: number, out = new THREE.Vector3()) => out.set(x, z, -y)

/** The file to load for a part: its own if listed, else its fallback. */
function resolveFile(def: PartDef, has: (f: string) => boolean): string | null {
  if (def.file && has(def.file)) return def.file
  if (def.fallbackFile && has(def.fallbackFile)) return def.fallbackFile
  return null
}

async function partsIndex(): Promise<Set<string> | null> {
  try {
    const r = await fetch('/parts/index.json', { cache: 'no-store' })
    if (!r.ok || !(r.headers.get('content-type') ?? '').includes('json')) return null
    return new Set<string>((await r.json()).files ?? [])
  } catch { return null }
}

/** Fallback when there is no manifest: HEAD each file and accept only a binary glTF. */
async function exists(file: string) {
  try {
    const r = await fetch(`/parts/${file}.glb`, { method: 'HEAD', cache: 'no-store' })
    const ct = r.headers.get('content-type') ?? ''
    return r.ok && !ct.includes('html')
  } catch { return false }
}

function planarUV(g: THREE.BufferGeometry) {
  const p = g.getAttribute('position') as THREE.BufferAttribute
  let uv = g.getAttribute('uv') as THREE.BufferAttribute | undefined
  if (!uv || uv.count !== p.count) {
    uv = new THREE.BufferAttribute(new Float32Array(p.count * 2), 2)
    g.setAttribute('uv', uv)
  }
  for (let i = 0; i < p.count; i++) {
    // movement-local x = three x, y = −three z
    uv.setXY(i, p.getX(i) / 40 + 0.5, -p.getZ(i) / 40 + 0.5)
  }
  uv.needsUpdate = true
}

function makeNode(def: PartDef, meta: Meta): PartNode {
  const root = new THREE.Group()
  root.name = def.id
  const pivot = new THREE.Group()
  pivot.name = `${def.id}:pivot`
  const axis = new THREE.Vector3()
  const m = def.motion
  const { frame, arbor } = frameOf(def, meta)
  if (frame !== 'movement' && meta.cage) {
    const carrier = new THREE.Group()
    carrier.name = `${def.id}:cage`
    m2t(meta.cage.cageXY[0], meta.cage.cageXY[1], 0, carrier.position)
    root.add(carrier)
    carrier.add(pivot)
    if (frame === 'cage-arbor') {
      const [x, y] = cageArborXY(arbor, meta)
      m2t(x, y, 0, axis)
    }
    pivot.position.copy(axis)
    return { def, root, carrier, space: carrier, pivot, meshes: [], materials: [], box: new THREE.Box3(), stagger: 0, unfocus: 0, axis, file: null }
  }
  root.add(pivot)
  if (m.type === 'arbor' || m.type === 'hand') {
    const [x, y] = arborXY(m.arbor, meta)
    m2t(x, y, 0, axis)
  } else if (m.type === 'procedural') {
    const [x, y] = arborXY(m.kind === 'mainspring' ? 'barrel' : 'balance', meta)
    m2t(x, y, 0, axis)
  } else if (m.type === 'stem') {
    m2t(0, 0, STEM_Z, axis)
  }
  pivot.position.copy(axis)
  return { def, root, carrier: null, space: root, pivot, meshes: [], materials: [], box: new THREE.Box3(), stagger: 0, unfocus: 0, axis, file: null }
}

/** Movement XY of a node's local origin (where its pivot sits at rest). */
function originXY(node: PartNode, meta: Meta): XY {
  const c = meta.cage
  if (node.carrier && c) return [c.cageXY[0] + node.axis.x, c.cageXY[1] - node.axis.z]
  return [node.axis.x, -node.axis.z]
}

function attach(node: PartNode, obj: THREE.Object3D, meta: Meta) {
  const parent = new THREE.Group()
  if (node.def.motion.type === 'stem') parent.position.set(0, -STEM_Z, 0)
  node.pivot.add(parent)
  obj.updateMatrixWorld(true)
  const list: THREE.Mesh[] = []
  obj.traverse((o) => { if ((o as THREE.Mesh).isMesh) list.push(o as THREE.Mesh) })
  const geoms = list.map((src) => {
    const g = src.geometry.clone()
    g.applyMatrix4(src.matrixWorld) // bake any node transform; GLB space = part space
    return g
  })
  // a G-01 escapement file standing in for a scaled G-02 in-cage part
  const fs = node.def.fallbackScale
  if (fs && node.file === node.def.fallbackFile) {
    const mat = new THREE.Matrix4().makeScale(fs.s, fs.s, fs.s).premultiply(new THREE.Matrix4().makeTranslation(0, fs.to - fs.from * fs.s, 0))
    for (const g of geoms) g.applyMatrix4(mat)
  }
  // parts placed at the cage axis are expected to be authored about it; one authored in full
  // movement coordinates instead (bbox centred on the cage, not the origin) is moved back
  const o = originXY(node, meta)
  if (meta.cage && Math.hypot(o[0], o[1]) > 3 && node.file?.startsWith('g02/')) {
    const b = new THREE.Box3()
    for (const g of geoms) { g.computeBoundingBox(); b.union(g.boundingBox!) }
    const c = b.getCenter(new THREE.Vector3())
    const cx = c.x, cy = -c.z
    if (Math.hypot(cx - o[0], cy - o[1]) < 3 && Math.hypot(cx, cy) > 3) {
      console.info(`[escapement] ${node.def.id}: authored in movement coordinates; moved onto its axis`)
      for (const g of geoms) g.translate(-o[0], 0, o[1])
    }
  }
  for (let i = 0; i < list.length; i++) {
    const src = list[i]
    const g = geoms[i]
    planarUV(g)
    g.computeBoundingBox()
    g.computeBoundingSphere()
    const slot = (Array.isArray(src.material) ? src.material[0] : src.material)?.name ?? 'steel_polished'
    const mat = makeMaterial(node.def.id, slot)
    const mesh = new THREE.Mesh(g, mat)
    mesh.name = `${node.def.id}:${slot}`
    mesh.castShadow = slot !== 'sapphire'
    mesh.receiveShadow = slot !== 'sapphire'
    mesh.userData.partId = node.def.id
    if (slot === 'sapphire') mesh.renderOrder = 10
    parent.add(mesh)
    node.meshes.push(mesh)
    node.materials.push(mat)
  }
}

function finishNode(node: PartNode) {
  node.root.updateMatrixWorld(true)
  node.box.makeEmpty()
  const inv = new THREE.Matrix4().copy(node.space.matrixWorld).invert()
  const b = new THREE.Box3()
  for (const mesh of node.meshes) {
    if (!mesh.geometry.boundingBox) mesh.geometry.computeBoundingBox()
    b.copy(mesh.geometry.boundingBox!).applyMatrix4(mesh.matrixWorld).applyMatrix4(inv)
    node.box.union(b)
  }
}

let loading: Promise<LoadResult> | null = null

export function loadParts(meta: Meta, onProgress: (done: number, total: number) => void): Promise<LoadResult> {
  if (loading) return loading
  loading = (async () => {
    const index = await partsIndex()
    const withFile = PARTS.filter((p) => p.file)
    const resolved = new Map<string, string>()
    if (index) withFile.forEach((p) => { const f = resolveFile(p, (x) => index.has(x)); if (f) resolved.set(p.id, f) })
    else {
      const ok = new Set<string>()
      const cands = [...new Set(withFile.flatMap((p) => [p.file!, ...(p.fallbackFile ? [p.fallbackFile] : [])]))]
      await Promise.all(cands.map(async (f) => { if (await exists(f)) ok.add(f) }))
      withFile.forEach((p) => { const f = resolveFile(p, (x) => ok.has(x)); if (f) resolved.set(p.id, f) })
    }
    const present = new Set(resolved.keys())
    const missing = withFile.filter((p) => !present.has(p.id)).map((p) => p.id)
    const fellBack = withFile.filter((p) => p.fallbackFile && resolved.get(p.id) === p.fallbackFile).map((p) => p.id)

    const loader = new GLTFLoader()
    const total = present.size
    let done = 0
    const nodes: PartNode[] = []
    const failed: string[] = []

    await Promise.all(withFile.filter((p) => present.has(p.id)).map(async (def) => {
      try {
        const file = resolved.get(def.id)!
        const gltf = await loader.loadAsync(`/parts/${file}.glb`)
        const node = makeNode(def, meta)
        node.file = file
        attach(node, gltf.scene, meta)
        nodes.push(node)
      } catch {
        failed.push(def.id)
      } finally {
        onProgress(++done, total)
      }
    }))

    // procedural springs
    const es = meta.escapement.hairspring
    const hairspring = new Hairspring(es)
    if (meta.cage) {
      // the in-cage hairspring is the G-01 one scaled: ribbon section too
      hairspring.thick *= meta.cage.scale
      hairspring.height *= meta.cage.scale
      hairspring.update(0, true)
    }
    const ms = MOVEMENT.zLevels.mainspring as [number, number]
    const mainspring = new Mainspring({ arborR: 1.3, wallR: 7.0, z0: ms[0], z1: ms[1] })
    for (const def of PARTS.filter((p) => p.motion.type === 'procedural')) {
      const node = makeNode(def, meta)
      const kind = (def.motion as { kind: 'mainspring' | 'hairspring' }).kind
      const mat = springMaterial(kind)
      const mesh = new THREE.Mesh(kind === 'hairspring' ? hairspring.geometry : mainspring.geometry, mat)
      mesh.name = def.id
      mesh.castShadow = true
      mesh.receiveShadow = true
      mesh.userData.partId = def.id
      mesh.frustumCulled = false
      node.pivot.add(mesh)
      node.meshes.push(mesh)
      node.materials.push(mat)
      nodes.push(node)
    }

    // keep PARTS order (stable draw order, stable stagger)
    const order = new Map(PARTS.map((p, i) => [p.id, i]))
    nodes.sort((a, b) => order.get(a.def.id)! - order.get(b.def.id)!)
    for (const n of nodes) finishNode(n)

    // stagger: within a group, parts that travel furthest leave first
    const groups = new Map<string, PartNode[]>()
    for (const n of nodes) {
      const g = groups.get(n.def.group) ?? []
      g.push(n)
      groups.set(n.def.group, g)
    }
    for (const g of groups.values()) {
      const ranked = [...g].sort((a, b) => Math.abs(b.def.lift) + Math.abs(b.def.slideX ?? 0) - (Math.abs(a.def.lift) + Math.abs(a.def.slideX ?? 0)))
      ranked.forEach((n, i) => { n.stagger = ranked.length > 1 ? i / (ranked.length - 1) : 0 })
    }

    const gone = [...missing, ...failed]
    if (gone.length) console.info(`[escapement] ${nodes.length - 2} parts loaded; not available yet: ${gone.join(', ')}`)
    if (fellBack.length) console.info(`[escapement] using the G-01 file for: ${fellBack.join(', ')}`)
    return { parts: nodes, byId: new Map(nodes.map((n) => [n.def.id, n])), hairspring, mainspring, missing: gone, fellBack }
  })()
  return loading
}
