/**
 * Post stack (raw `postprocessing`, so each stage is its own pass that can be switched off
 * without recompiling):
 *   RenderPass → N8AO (contact occlusion in a dense movement, half resolution)
 *   → depth of field (own pass, enabled only when pose.dof > 0; focused on the camera target)
 *   → bloom (highlights only) + AgX tone mapping as an effect + vignette → SMAA.
 * HalfFloat buffers so the dark backdrop gradients do not band. Renders at useFrame priority 1.
 */
import { useEffect, useMemo, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import {
  BloomEffect, DepthOfFieldEffect, EffectComposer, EffectPass, RenderPass, SMAAEffect,
  ToneMappingEffect, ToneMappingMode, VignetteEffect,
} from 'postprocessing'
import { N8AOPostPass } from 'n8ao'
import { HalfFloatType } from 'three'
import type { Rig } from './rig'
import { DEBUG, engine } from './engine'

/** depth of field works at CSS resolution whatever the pixel ratio */
const dofScale = (pr: number) => Math.min(1, 1 / pr)

export interface Quality { ao: boolean; bloom: boolean }

const TM = new URLSearchParams(typeof window !== 'undefined' ? window.location.search : '').get('tm')
const TONE = TM === 'aces' ? ToneMappingMode.ACES_FILMIC : TM === 'neutral' ? ToneMappingMode.NEUTRAL : ToneMappingMode.AGX

export function Post({ rig, quality }: { rig: React.RefObject<Rig | null>; quality: Quality }) {
  const gl = useThree((s) => s.gl)
  const scene = useThree((s) => s.scene)
  const camera = useThree((s) => s.camera)
  const size = useThree((s) => s.size)
  const dofOn = useRef(false)

  const p = useMemo(() => {
    const composer = new EffectComposer(gl, { frameBufferType: HalfFloatType, multisampling: 0 })
    composer.addPass(new RenderPass(scene, camera))
    const ao = new N8AOPostPass(scene, camera, 1, 1)
    Object.assign(ao.configuration, {
      aoRadius: 2.2, distanceFalloff: 0.6, intensity: 3, aoSamples: 6, denoiseSamples: 3,
      denoiseRadius: 8, denoiseIterations: 1, halfRes: true,
    })
    // N8AO auto-detects transparent materials (the crystals, any fading part) and then re-renders
    // the scene twice more every frame for transparency-aware AO. Not worth a third of the frame.
    ;(ao as unknown as { autoDetectTransparency: boolean }).autoDetectTransparency = false
    ao.configuration.transparencyAware = false
    composer.addPass(ao)
    const dof = new DepthOfFieldEffect(camera, { focusDistance: 150, focusRange: 40, bokehScale: 0, resolutionScale: 0.5 })
    // The effect's CoC, mask and far-field buffers ignore resolutionScale and run at drawing-buffer
    // size: at 2x that is 7-8 ms a frame on an M-series laptop. Blur is low-frequency, so the whole
    // effect works at CSS resolution; the in-focus image still comes from the full-size frame.
    const dofBase = dof.setSize.bind(dof)
    let inDof = false
    dof.setSize = (w: number, h: number) => {
      if (inDof) return dofBase(w, h) // the effect re-enters from its own resolution listener
      inDof = true
      const k = dofScale(gl.getPixelRatio())
      dofBase(Math.max(1, Math.round(w * k)), Math.max(1, Math.round(h * k)))
      inDof = false
    }
    const dofPass = new EffectPass(camera, dof)
    dofPass.enabled = false
    composer.addPass(dofPass)
    const bloom = new BloomEffect({ intensity: 0.16, luminanceThreshold: 3, luminanceSmoothing: 0.3, mipmapBlur: true, radius: 0.55, resolutionScale: 0.5 })
    const tone = new ToneMappingEffect({ mode: TONE })
    const vignette = new VignetteEffect({ offset: 0.32, darkness: 0.55 })
    const grade = new EffectPass(camera, bloom, tone, vignette)
    composer.addPass(grade)
    const smaa = new EffectPass(camera, new SMAAEffect())
    composer.addPass(smaa)
    return { composer, ao, dof, dofPass, bloom, grade, smaa }
  }, [gl, scene, camera])

  useEffect(() => { engine.post = p; return () => p.composer.dispose() }, [p])
  // r3f sets the drawing-buffer size from dpr; the composer follows the CSS size × pixel ratio
  useEffect(() => { p.composer.setSize(size.width, size.height) }, [p, size.width, size.height, gl])
  useFrame(() => {
    // dpr changes (adaptive quality) resize the drawing buffer without a size change
    const pr = gl.getPixelRatio()
    if ((p as { pr?: number }).pr !== pr) {
      ;(p as { pr?: number }).pr = pr
      p.composer.setSize(size.width, size.height)
      // at a high pixel ratio the pixels are already small; SMAA costs three full-res passes
      // (the last enabled pass must be the one that renders to screen)
      const aa = pr < 1.75 && !DEBUG.has('nosmaa')
      p.smaa.enabled = aa
      p.smaa.renderToScreen = aa
      p.grade.renderToScreen = !aa
    }
  }, 0)
  useEffect(() => {
    p.ao.enabled = quality.ao && !DEBUG.has('noao')
    p.bloom.intensity = quality.bloom && !DEBUG.has('nobloom') ? 0.16 : 0
  }, [p, quality])

  useFrame((_, dt) => {
    const r = rig.current
    if (r) {
      const k = Math.min(1, Math.max(0, r.dof))
      const on = k > 0.01 && !DEBUG.has('nodof')
      if (on !== dofOn.current) { p.dofPass.enabled = on; dofOn.current = on }
      if (on) {
        p.dof.target = r.targetWorld
        // the rig moves near/far with distance; the CoC depth reconstruction must follow
        p.dof.cocMaterial.adoptCameraSettings(camera)
        // a macro lens: the in-focus slab shrinks with strength and with distance to subject
        p.dof.cocMaterial.focusRange = (3 + 60 * (1 - k) * (1 - k)) * (r.dist / 100)
        // bokeh radius is in texels of the (smaller) working buffer
        p.dof.bokehScale = 3.5 * k * dofScale(gl.getPixelRatio())
      }
    }
    if (DEBUG.has('nopost')) gl.render(scene, camera)
    else p.composer.render(dt)
  }, 1)
  return null
}
