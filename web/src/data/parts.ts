/**
 * CONTRACT — the part registry of the calibre on this page (src/calibre). One entry per GLB in
 * /public/parts (plus the two procedural springs). Shared by the 3D engine (src/three) and the
 * story/UI layer (src/story, src/ui). Editorial copy about each part lives in src/content, keyed
 * by PartId. Types and GROUPS live in ./registry (a leaf module).
 */
import { CALIBRE } from '@/calibre'
import { byId, type PartDef } from './registry'

export { GROUPS, type GroupId, type Motion, type PartDef, type Frame } from './registry'

export const PARTS: PartDef[] = CALIBRE.parts

export const PART_BY_ID: Record<string, PartDef> = byId(PARTS)
