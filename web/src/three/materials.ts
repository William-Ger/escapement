/**
 * The ONLY owner of material parameters. GLB materials are slot names; every (part, slot) pair
 * gets its own MeshPhysicalMaterial built from SLOTS plus the part's finish (Geneva stripes,
 * perlage, snailing, circular graining, sunburst, brushing, dial grain, leather).
 * Runtime looks (group opacity, focus dimming, hover/selection) are applied through setLook().
 */
import * as THREE from 'three'
import type { FinishId, FinishMaps } from './finishes'
import { DEBUG } from './engine'
import { CALIBRE_ID } from '@/calibre/id'

export type Slot =
  | 'steel_polished' | 'steel_brushed' | 'rhodium' | 'brass' | 'gold' | 'blued_steel' | 'ruby'
  | 'dial' | 'dial_print' | 'lume' | 'case_polished' | 'case_brushed' | 'sapphire' | 'gasket' | 'leather'
  | 'mainspring' | 'ruthenium' | 'hand_ivory'

type Params = THREE.MeshPhysicalMaterialParameters & { envI?: number }

const lin = (r: number, g: number, b: number) => new THREE.Color().setRGB(r, g, b, THREE.SRGBColorSpace)

/** One table. Colours are sRGB-authored (converted to linear here); metals use measured-ish F0. */
const SLOTS: Record<Slot, Params> = {
  steel_polished: { color: lin(0.80, 0.81, 0.82), metalness: 1, roughness: 0.07, envI: 1.0 },
  steel_brushed: { color: lin(0.76, 0.77, 0.78), metalness: 1, roughness: 0.26, envI: 1.0 },
  mainspring: { color: lin(0.72, 0.73, 0.75), metalness: 1, roughness: 0.36, envI: 1.0 },
  rhodium: { color: lin(0.82, 0.82, 0.83), metalness: 1, roughness: 0.16, envI: 1.0 },
  // G-02's skeleton flats: dark anthracite plating, so the polished bevels and the steel cage read against it
  ruthenium: { color: lin(0.17, 0.175, 0.19), metalness: 1, roughness: 0.3, envI: 1.1 },
  // G-02's open-worked hands: polished steel vanishes against a skeleton movement, so they are lacquered ivory
  hand_ivory: { color: lin(0.95, 0.93, 0.86), metalness: 0, roughness: 0.4, emissive: lin(0.95, 0.9, 0.8), emissiveIntensity: 0.22, envI: 0.9 },
  // gilt brass train wheels: pale warm gold, not yellow
  brass: { color: lin(0.95, 0.80, 0.55), metalness: 1, roughness: 0.18, envI: 1.0 },
  gold: { color: lin(1.0, 0.82, 0.52), metalness: 1, roughness: 0.1, envI: 1.0 },
  // heat-blued steel: a thin oxide film over steel → deep blue with a violet/teal shift
  blued_steel: {
    color: lin(0.05, 0.10, 0.42), metalness: 1, roughness: 0.16, envI: 1.25,
    sheen: 0.35, sheenRoughness: 0.35, sheenColor: lin(0.30, 0.16, 0.70),
  },
  ruby: {
    color: lin(1.0, 0.36, 0.42), metalness: 0, roughness: 0.03, ior: 1.76, envI: 1.1,
    transmission: 1, thickness: 0.35, attenuationColor: lin(0.85, 0.03, 0.12), attenuationDistance: 0.22,
    emissive: lin(0.55, 0.02, 0.06), emissiveIntensity: 0.18, specularIntensity: 1,
  },
  dial: { color: lin(0.95, 0.93, 0.87), metalness: 0, roughness: 0.5, clearcoat: 0.35, clearcoatRoughness: 0.18, envI: 1.5 },
  dial_print: { color: lin(0.02, 0.02, 0.024), metalness: 0, roughness: 0.6, envI: 0.25 },
  lume: { color: lin(0.86, 0.9, 0.8), metalness: 0, roughness: 0.65, emissive: lin(0.5, 0.7, 0.5), emissiveIntensity: 0.02, envI: 0.6 },
  case_polished: { color: lin(0.80, 0.81, 0.82), metalness: 1, roughness: 0.045, envI: 1.0 },
  case_brushed: { color: lin(0.77, 0.78, 0.79), metalness: 1, roughness: 0.24, envI: 1.0 },
  sapphire: {
    // reflection-only glass: additive, so whatever is behind stays perfectly crisp
    color: new THREE.Color(0, 0, 0), metalness: 0, roughness: 0.02, ior: 1.77, envI: 1.0,
    specularColor: lin(0.72, 0.8, 1.0), specularIntensity: 0.4,
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
  },
  gasket: { color: lin(0.03, 0.03, 0.03), metalness: 0, roughness: 0.7, envI: 0.5 },
  leather: {
    color: lin(0.13, 0.07, 0.04), metalness: 0, roughness: 0.6, sheen: 0.35, sheenRoughness: 0.5,
    sheenColor: lin(0.35, 0.25, 0.2), envI: 0.5,
  },
}

export const SLOT_NAMES = Object.keys(SLOTS) as Slot[]
export const asSlot = (name: string): Slot => ((SLOTS as Record<string, Params>)[name] ? (name as Slot) : 'steel_polished')

interface FinishUse { id: FinishId; aniso: number; normal: number; rough?: number }

/** Which finish a (part, slot) wears. Movement-coordinate finishes line up across neighbouring bridges. */
function finishFor(part: string, slot: Slot): FinishUse | null {
  if (slot === 'case_brushed') return { id: 'brushed', aniso: 0.75, normal: 0.6 }
  if (slot === 'dial') return { id: 'dial', aniso: 0, normal: 0.5 }
  if (slot === 'leather') return { id: 'leather', aniso: 0, normal: 1.0 }
  if (slot === 'ruby' || slot === 'blued_steel' || slot === 'sapphire' || slot === 'dial_print') return null
  if (['barrel_bridge', 'train_bridge', 'balance_cock', 'tourbillon_bridge'].includes(part) && slot === 'rhodium') return { id: 'geneva', aniso: 0.8, normal: 1, rough: 0.2 }
  if (['mainplate', 'pallet_bridge'].includes(part) && slot === 'rhodium') return { id: 'perlage', aniso: 0.7, normal: 0.6, rough: 0.33 }
  // ruthenium (G-02 only): Geneva stripes on the bridges, perlage on the plate, a fine grain elsewhere (dial ring)
  if (slot === 'ruthenium') {
    if (['barrel_bridge', 'train_bridge', 'tourbillon_bridge'].includes(part)) return { id: 'geneva', aniso: 0.8, normal: 1, rough: 0.28 }
    if (part === 'mainplate') return { id: 'perlage', aniso: 0.7, normal: 0.6, rough: 0.36 }
    return { id: 'brushed', aniso: 0.6, normal: 0.4, rough: 0.3 }
  }
  if (['barrel', 'barrel_lid', 'ratchet_wheel'].includes(part)) return { id: 'snailing', aniso: 0.8, normal: 1, rough: 0.2 }
  if (part === 'crown_wheel') return { id: 'sunburst', aniso: 0.8, normal: 1, rough: 0.2 }
  if (['center_wheel', 'third_wheel', 'fourth_wheel', 'minute_wheel', 'hour_wheel', 'intermediate_setting_wheel', 'fixed_wheel'].includes(part) && slot === 'brass')
    return { id: 'circular', aniso: 0.85, normal: 1, rough: 0.22 }
  return null
}

export interface Look { opacity: number; dim: number; hover: boolean; selected: boolean }

interface Base {
  slot: Slot
  color: THREE.Color
  emissive: THREE.Color
  emissiveIntensity: number
  envI: number
  roughness: number
  transparent: boolean
  depthWrite: boolean
  finish: FinishUse | null
  part: string
  look: Look
}

const all = new Set<THREE.MeshPhysicalMaterial>()
const baseOf = new WeakMap<THREE.Material, Base>()
let envMap: THREE.Texture | null = null
let finishes: Record<FinishId, FinishMaps> | null = null

/** fades anisotropy and normal perturbation out on faces that are not facing ±Z (the planar UVs degenerate there) */
function patch(m: THREE.MeshPhysicalMaterial) {
  m.onBeforeCompile = (sh) => {
    sh.vertexShader = 'varying float vFacing;\n' + sh.vertexShader.replace(
      '#include <beginnormal_vertex>',
      '#include <beginnormal_vertex>\n\tvFacing = abs( normalize( objectNormal ).y );')
    sh.fragmentShader = 'varying float vFacing;\n' + sh.fragmentShader
      .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>')
      .replace('mapN.xy *= normalScale;', 'mapN.xy *= normalScale * smoothstep( 0.55, 0.92, vFacing );')
      .replace('material.anisotropy = length( anisotropyV );', 'material.anisotropy = length( anisotropyV ) * smoothstep( 0.6, 0.95, vFacing );')
      // geometric specular anti-aliasing: widen the lobe where the normal changes within a pixel
      // (tiny polished teeth and pivots otherwise sparkle)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
	{
		vec3 nDx = dFdx( vNormal ), nDy = dFdy( vNormal );
		float kr2 = min( 0.5 * ( dot( nDx, nDx ) + dot( nDy, nDy ) ), 0.12 );
		roughnessFactor = sqrt( clamp( roughnessFactor * roughnessFactor + kr2, 0.0, 1.0 ) );
	}`)
  }
  m.customProgramCacheKey = () => 'esc-facing-2'
}

export function makeMaterial(part: string, slotName: string): THREE.MeshPhysicalMaterial {
  let slot = asSlot(slotName)
  if (CALIBRE_ID === 'g02' && (part === 'hand_hour' || part === 'hand_minute') && slot === 'steel_polished') slot = 'hand_ivory'
  const { envI = 1, ...p } = SLOTS[slot]
  const m = new THREE.MeshPhysicalMaterial(p)
  if (DEBUG.has('notrans')) m.transmission = 0
  m.name = `${part}:${slot}`
  m.fog = false
  if (slot === 'leather' || slot === 'gasket') m.side = THREE.FrontSide
  patch(m)
  const b: Base = {
    slot, part,
    color: m.color.clone(), emissive: m.emissive.clone(), emissiveIntensity: m.emissiveIntensity,
    envI, roughness: m.roughness, transparent: m.transparent, depthWrite: m.depthWrite,
    finish: finishFor(part, slot),
    look: { opacity: 1, dim: 0, hover: false, selected: false },
  }
  baseOf.set(m, b)
  m.envMapIntensity = envI
  if (envMap) m.envMap = envMap
  if (finishes) applyFinish(m, b)
  all.add(m)
  return m
}

function applyFinish(m: THREE.MeshPhysicalMaterial, b: Base) {
  const f = b.finish
  if (!f || !finishes) return
  const maps = finishes[f.id]
  if (!maps) return
  m.normalMap = maps.normal
  m.normalScale.set(f.normal, f.normal)
  // the roughness map stores a multiplier around 0.5 (see finishes.worker.ts)
  m.roughnessMap = maps.rough
  m.roughness = (f.rough ?? b.roughness) * 2
  if (maps.aniso && f.aniso > 0) {
    m.anisotropyMap = maps.aniso
    m.anisotropy = f.aniso
  }
  m.needsUpdate = true
}

/** Called once the worker has delivered the finishing maps. */
export function setFinishes(f: Record<FinishId, FinishMaps>) {
  finishes = f
  for (const m of all) { const b = baseOf.get(m); if (b) applyFinish(m, b) }
}

/** Material-owned env map so per-slot envMapIntensity is honoured (see pipeline notes). */
export function setEnvMap(tex: THREE.Texture | null) {
  if (tex === envMap) return
  envMap = tex
  for (const m of all) { m.envMap = tex; m.needsUpdate = true }
  if (backdrop) { backdrop.envMap = tex; backdrop.needsUpdate = true }
}

let backdrop: THREE.MeshStandardMaterial | null = null

/** The dark warm seamless the watch sits on (fogged into the background with distance). */
export function backdropMaterial() {
  if (backdrop) return backdrop
  // the pool of light is painted into the seamless (a real spot would also hit the metal)
  const N = 256
  const data = new Uint8Array(N * N * 4)
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const x = (i + 0.5) / N * 2 - 1, y = (j + 0.5) / N * 2 - 1
    const r = Math.sqrt(x * x + y * y)
    // soft, slightly elongated pool; smooth fall-off to nothing at the edge
    const t = Math.max(0, 1 - Math.sqrt(x * x * 0.85 + y * y * 1.15))
    const v = Math.pow(t, 2.2) * (r < 1 ? 1 : 0)
    const k = (j * N + i) * 4
    data[k] = Math.round(255 * v); data[k + 1] = Math.round(255 * v * 0.86); data[k + 2] = Math.round(255 * v * 0.72); data[k + 3] = 255
  }
  const pool = new THREE.DataTexture(data, N, N)
  pool.colorSpace = THREE.SRGBColorSpace
  pool.magFilter = THREE.LinearFilter
  pool.minFilter = THREE.LinearMipmapLinearFilter
  pool.generateMipmaps = true
  pool.needsUpdate = true
  backdrop = new THREE.MeshStandardMaterial({
    color: lin(0.05, 0.043, 0.037), roughness: 0.95, metalness: 0, envMapIntensity: 0.02,
    emissive: new THREE.Color(1, 1, 1), emissiveMap: pool, emissiveIntensity: 0.05,
  })
  if (envMap) backdrop.envMap = envMap
  return backdrop
}

/** Hairspring / mainspring materials (not from GLBs). */
export function springMaterial(kind: 'hairspring' | 'mainspring') {
  return makeMaterial(kind, kind === 'hairspring' ? 'blued_steel' : 'mainspring')
}

const tmp = new THREE.Color()
const HOVER = new THREE.Color().setRGB(0.95, 0.85, 0.65)

/** Apply opacity / focus dim / hover / selection. Cheap when nothing changed. */
export function setLook(m: THREE.Material, look: Look) {
  const b = baseOf.get(m)
  if (!b) return
  const L = b.look
  if (L.opacity === look.opacity && L.dim === look.dim && L.hover === look.hover && L.selected === look.selected) return
  L.opacity = look.opacity; L.dim = look.dim; L.hover = look.hover; L.selected = look.selected
  const pm = m as THREE.MeshPhysicalMaterial
  const d = look.dim
  // recede: desaturate towards a slightly dark grey, darken, fade
  const lum = b.color.r * 0.2126 + b.color.g * 0.7152 + b.color.b * 0.0722
  tmp.setRGB(lum, lum, lum).lerp(b.color, 1 - 0.8 * d)
  pm.color.copy(tmp).multiplyScalar(1 - 0.5 * d)
  pm.envMapIntensity = b.envI * (1 - 0.55 * d)
  const glow = look.selected ? 0.16 : look.hover ? 0.06 : 0
  if (glow > 0) {
    pm.emissive.copy(HOVER)
    pm.emissiveIntensity = glow
  } else {
    pm.emissive.copy(b.emissive)
    pm.emissiveIntensity = b.emissiveIntensity * (1 - 0.7 * d)
  }
  if (b.slot === 'sapphire') {
    pm.opacity = look.opacity * (1 - 0.5 * d)
    return
  }
  const op = look.opacity * (1 - 0.15 * d)
  pm.opacity = op
  const transparent = op < 0.995
  if (pm.transparent !== transparent) {
    pm.transparent = transparent
    // keep depth for faders so a half-faded part does not show its own back faces
    pm.depthWrite = true
    pm.needsUpdate = true
  }
}

/** Flip every material to its transparent variant and back so both programs are compiled up front. */
export function forEachMaterial(fn: (m: THREE.MeshPhysicalMaterial, slot: Slot) => void) {
  for (const m of all) { const b = baseOf.get(m); if (b) fn(m, b.slot) }
}

export function slotOf(m: THREE.Material): Slot | null {
  return baseOf.get(m)?.slot ?? null
}

/** Does this material belong to glass the picker should see through? */
export const isGlass = (m: THREE.Material) => baseOf.get(m)?.slot === 'sapphire'

export function disposeMaterial(m: THREE.Material) {
  all.delete(m as THREE.MeshPhysicalMaterial)
  m.dispose()
}
