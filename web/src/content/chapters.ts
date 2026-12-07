/**
 * THE STORY of the calibre on this page: its chapters (src/content/<calibre>/chapters.ts), flattened
 * into beats. Each calibre's chapters module holds all its copy and camera keyframes.
 */
import { CALIBRE } from '@/calibre'
import type { Chapter } from './types'

export type { Spec, Block, Beat, Chapter } from './types'

export const CHAPTERS: Chapter[] = CALIBRE.chapters

/** "PLATE 06" */
export const plateNo = (i: number) => `Plate ${String(i).padStart(2, '0')}`

/** Flattened beats in reading order, each tagged with its chapter index. */
export const BEATS = CHAPTERS.flatMap((c, ci) => c.beats.map((b, bi) => ({ ...b, chapter: ci, index: bi })))

/** First flattened beat index of each chapter. */
export const CHAPTER_START = CHAPTERS.map((_, ci) => BEATS.findIndex((b) => b.chapter === ci))
