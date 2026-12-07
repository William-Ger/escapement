/** Shapes of the story and part copy, shared by every calibre's content. */
import type { Pose } from '@/state/stage'
import type { GroupId } from '@/data/registry'

export interface Spec { label: string; value: number | string; unit?: string; decimals?: number; group?: boolean }
export type Block =
  | { k: 'lede'; text: string }
  | { k: 'p'; text: string }
  | { k: 'step'; n: string; name: string; sub?: string; text: string }
  | { k: 'chain'; items: { name: string; value?: string }[]; result?: string }
  | { k: 'specs'; items: Spec[] }
  | { k: 'hero' }
  | { k: 'cta' }

export interface Beat {
  pose: Pose
  blocks: Block[]
  /** first beat of a chapter carries the plate number and title */
  head?: boolean
  /** labels computed from the live interpolated pose (e.g. wheel speeds at the current timeScale) */
  live?: (p: Pose) => Pose['labels']
  /** relative height of the beat's scroll block (1 = default) */
  size?: number
}

export interface Chapter {
  id: string
  title: string
  /** short name for the progress rail */
  rail: string
  side: 'left' | 'right' | 'center'
  accent?: 'brass' | 'ruby'
  beats: Beat[]
}

export interface PartCopy {
  /** list name when the registry label is ambiguous (two "Strap", two "Bridge screws") */
  name?: string
  what: string
  numbers: [string, string][]
  /** CHAPTERS index whose story covers the part ("replay chapter"); omitted when the story does not */
  chapter?: number
}

/** A system of the explore part list. */
export interface System { id: string; title: string; groups: GroupId[] }
