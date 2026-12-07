import type { Camera } from 'three'
/** Engine handles for the dev harness (window.__watch.engine) and the explore layer. */
import type { Rig } from './rig'
import type { LoadResult } from './loader'
import type { Meta } from './meta'
import type { Pose } from '@/state/stage'

/** dev switches: ?debug=nobloom,nofinish,noao,nopool,nokey */
export const DEBUG = new Set((typeof window !== 'undefined' ? new URLSearchParams(window.location.search).get('debug') ?? '' : '').split(',').filter(Boolean))

export const engine = {
  rig: null as Rig | null,
  parts: null as LoadResult | null,
  meta: null as Meta | null,
  settled: false,
  frame: 0,
  /** load phase timings (ms since navigation start) */
  timings: {} as Record<string, number>,
  gpu: '',
  dpr: 1,
  /** dev harness: a pose that wins over stage.target (so the story layer cannot overwrite it) */
  override: null as Pose | null,
  /** dev harness: part ids to hide outright */
  hide: new Set<string>(),
  /** the r3f camera (read by the harness) */
  camera: null as Camera | null,
  /** dev harness: renderer, scene and post stack (scripts/perf.mjs toggles stages live) */
  gl: null as unknown,
  scene: null as unknown,
  post: null as unknown,
  /** pin simTime (seconds) for reproducible stills; null = run */
  pin(t: number | null) { if (this.rig) this.rig.pinned = t },
}
