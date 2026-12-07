/**
 * Explore mode: damped OrbitControls replace the pose camera; hover/click picking on parts
 * (BVH-accelerated, ignores hidden or faded parts and lets rays pass through the crystals);
 * the orbit target eases to the selected part.
 */
import { useEffect, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import { OrbitControls } from '@react-three/drei'
import * as THREE from 'three'
import type { OrbitControls as OrbitControlsImpl } from 'three-stdlib'
import { acceleratedRaycast, computeBoundsTree } from 'three-mesh-bvh'
import { useUI } from '@/state/stage'
import { isGlass } from './materials'
import type { Rig } from './rig'

const ORIGIN = new THREE.Vector3(0, 0, 0)
let bvhReady = false
function ensureBVH(root: THREE.Object3D) {
  if (bvhReady) return
  root.traverse((o) => {
    const m = o as THREE.Mesh
    if (!m.isMesh || m.userData.procedural) return
    const g = m.geometry as THREE.BufferGeometry & { boundsTree?: unknown; computeBoundsTree?: typeof computeBoundsTree }
    if (!g.boundsTree && m.name !== 'hairspring' && m.name !== 'mainspring') {
      g.computeBoundsTree = computeBoundsTree
      g.computeBoundsTree()
      m.raycast = acceleratedRaycast
    }
  })
  bvhReady = true
}

function shown(o: THREE.Object3D | null): boolean {
  for (; o; o = o.parent) if (!o.visible) return false
  return true
}

export function Explore({ rig, enabled }: { rig: React.RefObject<Rig | null>; enabled: boolean }) {
  const controls = useRef<OrbitControlsImpl>(null)
  const camera = useThree((s) => s.camera) as THREE.PerspectiveCamera
  const gl = useThree((s) => s.gl)
  const size = useThree((s) => s.size)
  const ray = useRef(new THREE.Raycaster())
  const ndc = useRef(new THREE.Vector2())
  const dirty = useRef(false)
  const down = useRef<[number, number] | null>(null)
  const goal = useRef<THREE.Vector3 | null>(null)
  const was = useRef(false)
  /** seconds left of the pull-back to a whole-watch view after entering explore */
  const entry = useRef(0)

  // entering / leaving explore
  useEffect(() => {
    const r = rig.current
    if (!r) return
    if (enabled) {
      r.driveCamera = false
      entry.current = 1.6
      ensureBVH(r.watch)
      const c = controls.current
      if (c) { c.target.copy(r.targetWorld); c.update() }
      // keep the story's screen shift out of explore: the orbit centre is the screen centre
      r.setShift(camera, size, 0, 0)
    } else if (was.current) {
      r.syncFromCamera(camera, controls.current?.target ?? r.targetWorld)
      r.driveCamera = true
      useUI.getState().hover(null)
      gl.domElement.style.cursor = ''
    }
    was.current = enabled
  }, [enabled, rig, camera, gl, size])

  // pointer handling on the canvas (only receives events in explore mode)
  useEffect(() => {
    if (!enabled) return
    const el = gl.domElement
    const move = (e: PointerEvent) => {
      const b = el.getBoundingClientRect()
      ndc.current.set(((e.clientX - b.left) / b.width) * 2 - 1, -((e.clientY - b.top) / b.height) * 2 + 1)
      dirty.current = true
    }
    const pdown = (e: PointerEvent) => { down.current = [e.clientX, e.clientY]; entry.current = 0 }
    const up = (e: PointerEvent) => {
      const d = down.current
      down.current = null
      if (!d || Math.hypot(e.clientX - d[0], e.clientY - d[1]) > 4) return
      move(e)
      const id = pick()
      useUI.getState().select(id)
    }
    const leave = () => { useUI.getState().hover(null); el.style.cursor = '' }
    el.addEventListener('pointermove', move)
    el.addEventListener('pointerdown', pdown)
    el.addEventListener('pointerup', up)
    el.addEventListener('pointerleave', leave)
    return () => {
      el.removeEventListener('pointermove', move)
      el.removeEventListener('pointerdown', pdown)
      el.removeEventListener('pointerup', up)
      el.removeEventListener('pointerleave', leave)
    }
  })

  function pick(): string | null {
    const r = rig.current
    if (!r) return null
    ray.current.setFromCamera(ndc.current, camera)
    const hits = ray.current.intersectObject(r.watch, true)
    for (const h of hits) {
      const m = h.object as THREE.Mesh
      const mat = m.material as THREE.Material
      if (!m.userData.partId || isGlass(mat) || !shown(m)) continue
      if (mat.transparent && (mat as THREE.MeshPhysicalMaterial).opacity < 0.35) continue
      return m.userData.partId as string
    }
    return null
  }

  // selection → ease the orbit target to the part
  const selected = useUI((s) => s.selected)
  useEffect(() => {
    const r = rig.current
    if (!enabled || !r || !selected) { goal.current = null; return }
    goal.current = r.partCenter(selected, new THREE.Vector3())
  }, [selected, enabled, rig])

  useFrame((_, dt) => {
    if (!enabled) return
    const c = controls.current
    if (c && entry.current > 0) {
      // story close-ups leave the camera millimetres from one part: ease out to the whole watch
      entry.current -= dt
      const k = 1 - Math.exp(-dt * 4.5)
      c.target.lerp(ORIGIN, k)
      const off = camera.position.clone().sub(c.target)
      const d = off.length()
      const nd = d + (150 - d) * k
      off.y = Math.max(off.y, d * 0.55)
      off.setLength(nd)
      camera.position.copy(c.target).add(off)
    }
    if (c && goal.current) {
      const k = 1 - Math.exp(-dt * 5)
      c.target.lerp(goal.current, k)
      if (c.target.distanceTo(goal.current) < 0.01) goal.current = null
    }
    if (dirty.current) {
      dirty.current = false
      const id = pick()
      const ui = useUI.getState()
      if (ui.hovered !== id) ui.hover(id)
      gl.domElement.style.cursor = id ? 'pointer' : ''
    }
    if (c) {
      const d = camera.position.distanceTo(c.target)
      camera.near = Math.max(0.5, d * 0.2)
      camera.far = d * 2 + 300
      camera.updateProjectionMatrix()
    }
  })

  if (!enabled) return null
  return (
    <OrbitControls
      ref={controls}
      enableDamping
      dampingFactor={0.08}
      rotateSpeed={0.6}
      zoomSpeed={0.7}
      minDistance={12}
      maxDistance={400}
      enablePan
      makeDefault={false}
    />
  )
}
