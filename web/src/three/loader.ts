/**
 * Loads every PartDef GLB that exists (per /parts/index.json, so nothing missing is requested),
 * replaces slot materials, regenerates the planar UVs from positions, and builds the hierarchy:
 *
 *   root   (explode offset, keyless state transform, click flick)       one per part
 *   └ pivot (at the arbor / stem axis; carries the sim angle)
 *     └ inner (stem parts only: undoes the stem-axis offset)
 *       └ meshes
 *
 * World units are millimetres; three position = movement (x, z, −y).
 */
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { PARTS, type PartDef } from '@/data/parts'
import { makeMaterial, springMaterial } from './materials'
import { arborXY, MOVEMENT, type Meta } from './meta'
import { Hairspring, Mainspring } from './springs'

export const STEM_Z = -2.6

export interface PartNode {
  def: PartDef
  root: THREE.Group
  pivot: THREE.Group
  meshes: THREE.Mesh[]
  materials: THREE.Material[]
  /** bounding box in root space (three coords) */
  box: THREE.Box3
  /** order in which parts peel off when their group explodes (0 = first) */
  stagger: number
  /** damped 0..1: how far this part is out of focus */
  unfocus: number
  /** arbor position in three coords (pivot position) */
  axis: THREE.Vector3
}

export interface LoadResult {
  parts: PartNode[]
  byId: Map<string, PartNode>
  hairspring: Hairspring
  mainspring: Mainspring
  missing: string[]
}

/** movement → three */
export const m2t = (x: number, y: number, z: number, out = new THREE.Vector3()) => out.set(x, z, -y)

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
  root.add(pivot)
  const axis = new THREE.Vector3()
  const m = def.motion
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
  return { def, root, pivot, meshes: [], materials: [], box: new THREE.Box3(), stagger: 0, unfocus: 0, axis }
}

function attach(node: PartNode, obj: THREE.Object3D) {
  const parent = new THREE.Group()
  if (node.def.motion.type === 'stem') parent.position.set(0, -STEM_Z, 0)
  node.pivot.add(parent)
  obj.updateMatrixWorld(true)
  const list: THREE.Mesh[] = []
  obj.traverse((o) => { if ((o as THREE.Mesh).isMesh) list.push(o as THREE.Mesh) })
  for (const src of list) {
    const g = src.geometry.clone()
    g.applyMatrix4(src.matrixWorld) // bake any node transform; GLB space = part space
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
  const inv = new THREE.Matrix4().copy(node.root.matrixWorld).invert()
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
    const present = new Set<string>()
    if (index) withFile.forEach((p) => index.has(p.file!) && present.add(p.id))
    else await Promise.all(withFile.map(async (p) => { if (await exists(p.file!)) present.add(p.id) }))
    const missing = withFile.filter((p) => !present.has(p.id)).map((p) => p.id)

    const loader = new GLTFLoader()
    const total = present.size
    let done = 0
    const nodes: PartNode[] = []
    const failed: string[] = []

    await Promise.all(withFile.filter((p) => present.has(p.id)).map(async (def) => {
      try {
        const gltf = await loader.loadAsync(`/parts/${def.file}.glb`)
        const node = makeNode(def, meta)
        attach(node, gltf.scene)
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
    return { parts: nodes, byId: new Map(nodes.map((n) => [n.def.id, n])), hairspring, mainspring, missing: gone }
  })()
  return loading
}
