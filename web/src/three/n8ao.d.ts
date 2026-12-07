/** Minimal typing for the parts of n8ao the post stack uses. */
declare module 'n8ao' {
  import type { Pass } from 'postprocessing'
  import type { Camera, Scene } from 'three'
  export class N8AOPostPass extends Pass {
    constructor(scene: Scene, camera: Camera, width?: number, height?: number)
    configuration: Record<string, unknown> & { aoSamples: number; halfRes: boolean }
  }
}
