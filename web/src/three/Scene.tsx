/**
 * The studio: an in-scene light tent (Lightformers baked into the environment), a key light that
 * casts the contact and inter-part shadows, a dark warm seamless with a pool of light, and the
 * watch itself (loaded parts + procedural springs) driven by the rig.
 */
import { useEffect, useMemo, useRef, useState } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import { Environment, Lightformer } from '@react-three/drei'
import * as THREE from 'three'
import { telemetry, useUI } from '@/state/stage'
import { loadFinishes } from './finishes'
import { loadParts, type LoadResult } from './loader'
import { backdropMaterial, forEachMaterial, setEnvMap, setFinishes } from './materials'
import { defaultMeta, loadMeta, MOVEMENT, type Meta } from './meta'
import { Rig } from './rig'
import { Sim } from './sim'
import { Post, type Quality } from './post'
import { LabelDriver } from './labels'
import { Explore } from './explore'
import { engine, DEBUG } from './engine'

export const BACKGROUND = new THREE.Color().setRGB(0.0009, 0.0008, 0.0007)

function nowSeconds() {
  const d = new Date()
  return d.getHours() * 3600 + d.getMinutes() * 60 + d.getSeconds() + d.getMilliseconds() / 1000
}

function Studio() {
  return (
    <Environment resolution={512} frames={1} environmentIntensity={1}>
      {/* the tent: a dim warm dome so polished metal never mirrors pure black, brighter overhead */}
      <mesh scale={900}>
        <sphereGeometry args={[1, 32, 16]} />
        <shaderMaterial side={THREE.BackSide} toneMapped={false}
          vertexShader="varying vec3 d; void main(){ d = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }"
          fragmentShader="varying vec3 d; void main(){ float h = smoothstep(-0.25, 0.9, d.y); gl_FragColor = vec4(mix(vec3(0.035,0.03,0.026), vec3(0.15,0.14,0.13), h*h), 1.0); }" />
      </mesh>
      {/* big overhead softbox: broad gradients across plates and bridges */}
      <Lightformer form="rect" intensity={2.0} color="#fff6ea" scale={[130, 320, 1]} position={[-120, 420, 30]} target={[0, 0, 0]} />
      <Lightformer form="rect" intensity={1.3} color="#fff6ea" scale={[110, 320, 1]} position={[130, 420, 10]} target={[0, 0, 0]} />
      {/* key softbox, front left */}
      <Lightformer form="rect" intensity={2.0} color="#fff3e2" scale={[200, 260, 1]} position={[-300, 220, 220]} target={[0, 0, 0]} />
      {/* strip lights: crisp highlight lines along bevels and teeth */}
      <Lightformer form="rect" intensity={3.2} color="#ffffff" scale={[22, 420, 1]} position={[340, 160, -40]} target={[0, 0, 0]} />
      <Lightformer form="rect" intensity={2.2} color="#f4f6ff" scale={[420, 18, 1]} position={[0, 140, -360]} target={[0, 0, 0]} />
      <Lightformer form="rect" intensity={1.4} color="#ffffff" scale={[16, 300, 1]} position={[-360, 90, -180]} target={[0, 0, 0]} />
      {/* warm kicker low on the right */}
      <Lightformer form="rect" intensity={1.2} color="#ffb874" scale={[140, 60, 1]} position={[240, 50, 300]} target={[0, 0, 0]} />
      {/* faint warm bounce from the seamless below */}
      <Lightformer form="circle" intensity={0.18} color="#5a4636" scale={[700, 700, 1]} position={[0, -260, 0]} target={[0, 0, 0]} />
      {/* a ring for round highlights on screw heads and jewels */}
      <Lightformer form="ring" intensity={1.2} color="#ffffff" scale={[60, 60, 1]} position={[120, 380, 120]} target={[0, 0, 0]} />
    </Environment>
  )
}

export function Scene({ quality, explore }: { quality: Quality; explore: boolean }) {
  const { gl, scene, camera, size } = useThree()
  engine.camera = camera
  engine.gl = gl
  engine.scene = scene
  const flipG = useMemo(() => new THREE.Group(), [])
  const spinG = useMemo(() => new THREE.Group(), [])
  const watch = useMemo(() => new THREE.Group(), [])
  const rig = useRef<Rig | null>(null)
  const meta = useRef<Meta>(defaultMeta())
  const [, setReady] = useState(false)
  const key = useRef<THREE.DirectionalLight>(null)
  const floor = useRef<THREE.Mesh>(null)
  const floorY = useRef(-7)
  const floorMat = useMemo(() => backdropMaterial(), [])

  if (!rig.current) {
    watch.name = 'watch'
    watch.add(flipG)
    flipG.add(spinG)
    const sim = new Sim(MOVEMENT, meta.current, nowSeconds())
    rig.current = new Rig(sim, meta.current, flipG, spinG, watch)
    engine.rig = rig.current
  }

  // load meta, parts and finishes; then pre-compile both opaque and transparent variants
  useEffect(() => {
    let alive = true
    const r = rig.current!
    const progress = { parts: 0, partsTotal: 1, fin: 0, finTotal: 8 }
    const report = (extra = 0) => {
      const p = (progress.parts / Math.max(1, progress.partsTotal)) * 0.7 + (progress.fin / progress.finTotal) * 0.25 + extra
      telemetry.loaded = Math.min(0.99, p)
    }
    const maxAniso = gl.capabilities.getMaxAnisotropy()
    const finishesP = loadFinishes(Math.min(16, maxAniso), (n, t) => { progress.fin = n; progress.finTotal = t; report() })
    let res: LoadResult | null = null
    ;(async () => {
      const T = (k: string) => { engine.timings[k] = Math.round(performance.now()) }
      T('start')
      const m = await loadMeta()
      T('meta')
      if (!alive) return
      meta.current = m
      r.setMeta(m)
      r.sim.setMeta(m)
      res = await loadParts(m, (d, t) => { progress.parts = d; progress.partsTotal = t; report() })
      if (!alive) return
      T('parts')
      for (const n of res.parts) spinG.add(n.root)
      r.setParts(res)
      const fin = await finishesP
      if (!alive) return
      T('finishes')
      if (!DEBUG.has('nofinish')) setFinishes(fin)
      // pre-warm: both variants of every material, with everything visible
      const vis = res.parts.map((n) => n.root.visible)
      res.parts.forEach((n) => { n.root.visible = true })
      try {
        await gl.compileAsync(scene, camera)
        forEachMaterial((mat, slot) => { if (slot !== 'sapphire') { mat.transparent = true; mat.needsUpdate = true } })
        await gl.compileAsync(scene, camera)
      } catch { /* compileAsync is an optimisation only */ }
      forEachMaterial((mat, slot) => { if (slot !== 'sapphire') { mat.transparent = mat.opacity < 0.995; mat.needsUpdate = true } })
      res.parts.forEach((n, i) => { n.root.visible = vis[i] })
      T('compiled')
      if (!alive) return
      engine.parts = res
      engine.meta = m
      telemetry.loaded = 1
      setReady(true)
    })()
    return () => {
      alive = false
      if (res) for (const n of res.parts) spinG.remove(n.root)
    }
  }, [gl, scene, camera, spinG])

  useEffect(() => {
    scene.background = BACKGROUND
    scene.fog = new THREE.Fog(BACKGROUND, 200, 600)
    gl.toneMappingExposure = 1.3
    return () => { scene.fog = null }
  }, [scene, gl])

  // key light shadow frustum hugging the watch
  useEffect(() => {
    const k = key.current
    if (!k) return
    const c = k.shadow.camera as THREE.OrthographicCamera
    c.left = -42; c.right = 42; c.top = 42; c.bottom = -42; c.near = 50; c.far = 520
    c.updateProjectionMatrix()
    k.shadow.mapSize.set(2048, 2048)
    k.shadow.bias = -0.00012
    k.shadow.normalBias = 0.012
    k.shadow.radius = 3
    k.shadow.blurSamples = 8
  }, [])

  useFrame((state, dt) => {
    const r = rig.current
    if (!r) return
    // the env map is generated by <Environment>; give it to the materials so per-slot levels hold
    if (scene.environment) setEnvMap(scene.environment)
    const frameDt = Math.min(dt, 0.25)
    r.update(frameDt, camera as THREE.PerspectiveCamera, size)
    // floor follows the lowest visible part so exploded parts never sink into it
    const want = Math.min(-6.8, r.minY - 1.2)
    floorY.current += (want - floorY.current) * (1 - Math.exp(-frameDt * 4))
    if (floor.current) floor.current.position.y = floorY.current
    const fog = scene.fog as THREE.Fog | null
    if (fog) {
      const d = state.camera.position.distanceTo(r.targetWorld)
      fog.near = d + 40
      fog.far = d + 420
    }
    const k = key.current
    if (k) {
      k.target.position.copy(r.targetWorld).setY(0)
      k.position.copy(k.target.position).add(KEY_DIR)
      k.target.updateMatrixWorld()
    }
    // the painted pool stays centred under the watch
    if (floor.current) { floor.current.position.x = r.targetWorld.x; floor.current.position.z = r.targetWorld.z }
    // the jewels are the only refractive parts and are a few pixels wide: their background copy
    // of the scene does not need full resolution
    gl.transmissionResolutionScale = 0.35
    gl.shadowMap.autoUpdate = false
    if (engine.frame % 2 === 0) gl.shadowMap.needsUpdate = true
    engine.settled = r.settled
    engine.frame++
  })

  const ui = useUI((s) => s.mode)

  return (
    <>
      <Studio />
      <ambientLight intensity={0.03} color="#ffe9d6" />
      <directionalLight ref={key} castShadow intensity={DEBUG.has('nokey') ? 0 : 0.75} color="#fff4e6" position={[-90, 260, 120]} />
      <primitive object={watch} />
      <mesh ref={floor} rotation-x={-Math.PI / 2} position-y={-7} receiveShadow material={floorMat}>
        <planeGeometry args={[420, 420]} />
      </mesh>
      <LabelDriver rig={rig} />
      <Explore rig={rig} enabled={explore && ui === 'explore'} />
      <Post rig={rig} quality={quality} />
    </>
  )
}

const KEY_DIR = new THREE.Vector3(-110, 260, 140)
