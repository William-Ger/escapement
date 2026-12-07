/** Explore-mode control state and the Pose it produces. */
import { create } from 'zustand'
import { defaultPose, useUI, type Pose } from '@/state/stage'
import { GROUPS, PART_BY_ID, type GroupId } from '@/data/parts'
import { CALIBRE_ID } from '@/calibre'
import { partName, PART_COPY } from '@/content/parts'

/** Speed stops, simulation seconds per real second. */
export const SPEEDS: { v: number; label: string }[] = [
  { v: 0.01, label: '1/100' }, { v: 0.02, label: '1/50' }, { v: 0.05, label: '1/20' },
  { v: 0.1, label: '1/10' }, { v: 0.25, label: '1/4' }, { v: 1, label: 'Real time' },
  { v: 10, label: '×10' }, { v: 60, label: '×60' }, { v: 600, label: '×600' }, { v: 3600, label: '×3600' },
]
export const REAL_TIME = SPEEDS.findIndex((s) => s.v === 1)

/** Layer toggles shown to the reader; each drives one or more groups' opacity. */
const G01_LAYERS: { id: string; label: string; groups: GroupId[] }[] = [
  { id: 'case', label: 'Case and strap', groups: ['case'] },
  { id: 'crystal', label: 'Crystal and bezel', groups: ['crystal'] },
  { id: 'caseback', label: 'Caseback', groups: ['caseback'] },
  { id: 'dial', label: 'Dial and hands', groups: ['dial', 'hands'] },
  { id: 'motion', label: 'Motion works', groups: ['motion'] },
  { id: 'keyless', label: 'Winding and setting', groups: ['keyless'] },
  { id: 'bridges', label: 'Bridges', groups: ['bridges'] },
  { id: 'plate', label: 'Mainplate', groups: ['plate'] },
  { id: 'power', label: 'Barrel and winding wheels', groups: ['power'] },
  { id: 'train', label: 'Going train', groups: ['train'] },
  { id: 'escapement', label: 'Escapement', groups: ['escapement'] },
  { id: 'balance', label: 'Balance and cock', groups: ['balance'] },
]
/** G-02: no balance cock; the cage and its bridge are their own layer */
const G02_LAYERS = [
  ...G01_LAYERS.map((l) => (l.id === 'balance' ? { ...l, label: 'Balance and hairspring' } : l)),
  { id: 'tourbillon', label: 'Tourbillon cage and bridge', groups: ['tourbillon'] as GroupId[] },
]
export const LAYERS = CALIBRE_ID === 'g02' ? G02_LAYERS : G01_LAYERS

const allGroups = (v: number) => Object.fromEntries(GROUPS.map((g) => [g, v])) as Record<GroupId, number>
const allLayers = (v: boolean) => Object.fromEntries(LAYERS.map((l) => [l.id, v])) as Record<string, boolean>

interface Explore {
  explode: Record<GroupId, number>
  speed: number
  layers: Record<string, boolean>
  flipped: boolean
  crownOut: boolean
  winding: boolean
  setExplodeAll: (v: number) => void
  setExplode: (g: GroupId, v: number) => void
  setSpeed: (i: number) => void
  toggleLayer: (id: string, on?: boolean) => void
  flip: () => void
  setCrownOut: (v: boolean) => void
  setWinding: (v: boolean) => void
  reset: () => void
}

const initial = () => ({
  explode: allGroups(0), speed: REAL_TIME, layers: allLayers(true),
  // G-01 opens on its display back; the G-02 skeleton opens on its dial, where the cage shows
  flipped: CALIBRE_ID !== 'g02', crownOut: false, winding: false,
})

export const useExplore = create<Explore>((set) => ({
  ...initial(),
  setExplodeAll: (v) => set({ explode: allGroups(v) }),
  setExplode: (g, v) => set((s) => ({ explode: { ...s.explode, [g]: v } })),
  setSpeed: (speed) => set({ speed }),
  toggleLayer: (id, on) => set((s) => ({ layers: { ...s.layers, [id]: on ?? !s.layers[id] } })),
  flip: () => set((s) => ({ flipped: !s.flipped })),
  setCrownOut: (crownOut) => set({ crownOut }),
  setWinding: (winding) => set({ winding }),
  reset: () => set(initial()),
}))

/** Overall explode = the mean of the groups (what the main slider shows). */
export const overallExplode = (e: Record<GroupId, number>) => GROUPS.reduce((s, g) => s + e[g], 0) / GROUPS.length

/** The Pose the explore controls describe. The engine orbits freely, so `cam` is only a home. */
export function explorePose(): Pose {
  const s = useExplore.getState()
  const { selected, hovered } = useUI.getState()
  const p = defaultPose()
  p.cam = { target: [0, 0, -1.5], az: -12, el: 58, dist: 140, fov: 28, shift: [0, 0] }
  p.flip = s.flipped ? 1 : 0
  p.explode = { ...s.explode }
  const opacity = allGroups(1)
  for (const l of LAYERS) if (!s.layers[l.id]) for (const g of l.groups) opacity[g] = 0
  p.opacity = opacity
  p.timeScale = SPEEDS[s.speed].v
  p.crownOut = s.crownOut ? 1 : 0
  p.crownTurn = s.winding ? 2 : 0
  p.wound = -1
  const focusId = selected ?? null
  if (focusId) {
    p.focus = hovered && hovered !== focusId ? [focusId, hovered] : [focusId]
    p.dim = 0.62
    const c = PART_COPY[focusId]
    p.labels = [{ part: focusId, title: partName(focusId), sub: c?.numbers[0]?.join(' ') }]
  }
  return p
}

/** Make sure the selected part's layer is visible. */
export function revealPart(id: string) {
  const g = PART_BY_ID[id]?.group
  const layer = LAYERS.find((l) => l.groups.includes(g))
  if (layer && !useExplore.getState().layers[layer.id]) useExplore.getState().toggleLayer(layer.id, true)
}
