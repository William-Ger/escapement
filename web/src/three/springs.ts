/**
 * Procedural springs as ribbons with a rectangular section; geometry buffers are rewritten in
 * place every frame (no per-frame allocation). Geometry is in three.js coordinates local to the
 * spring's arbor: movement (x, y, z) → three (x, z, −y).
 *
 *  - Hairspring: flat Archimedean spiral from the collet (turns with the balance) to the stud
 *    (fixed). Coils open and close between the clamped ends as the balance swings.
 *  - Mainspring: coils packed against the barrel wall when let down, wrapped round the arbor
 *    when wound; the inner end turns with the arbor, the outer end is hooked to the barrel.
 */
import * as THREE from 'three'

const TAU = Math.PI * 2

/** A ribbon along a planar centre line: 4 faces × 2 verts per ring (hard edges). */
class Ribbon {
  readonly geometry = new THREE.BufferGeometry()
  readonly n: number
  private pos: Float32Array
  private nor: Float32Array
  readonly cx: Float32Array
  readonly cy: Float32Array
  private posAttr: THREE.BufferAttribute
  private norAttr: THREE.BufferAttribute

  /** @param ccw spiral turns counter-clockwise (movement frame) as s increases */
  constructor(n: number, ccw: boolean) {
    this.n = n
    this.pos = new Float32Array(n * 8 * 3)
    this.nor = new Float32Array(n * 8 * 3)
    this.cx = new Float32Array(n)
    this.cy = new Float32Array(n)
    const idx = new Uint32Array((n - 1) * 4 * 6)
    let o = 0
    for (let i = 0; i < n - 1; i++) {
      for (let f = 0; f < 4; f++) {
        const p0 = i * 8 + f * 2, q0 = p0 + 1, p1 = p0 + 8, q1 = q0 + 8
        if (ccw) { idx[o++] = p0; idx[o++] = q0; idx[o++] = p1; idx[o++] = q0; idx[o++] = q1; idx[o++] = p1 }
        else { idx[o++] = p0; idx[o++] = p1; idx[o++] = q0; idx[o++] = q0; idx[o++] = p1; idx[o++] = q1 }
      }
    }
    this.posAttr = new THREE.BufferAttribute(this.pos, 3).setUsage(THREE.DynamicDrawUsage)
    this.norAttr = new THREE.BufferAttribute(this.nor, 3).setUsage(THREE.DynamicDrawUsage)
    this.geometry.setAttribute('position', this.posAttr)
    this.geometry.setAttribute('normal', this.norAttr)
    this.geometry.setIndex(new THREE.BufferAttribute(idx, 1))
    // uv for the planar-uv convention (unused by spring materials, kept for consistency)
    this.geometry.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(n * 8 * 2), 2))
  }

  /** Build the section around the centre line (cx, cy). thick = radial, z0..z1 = movement z. */
  build(thick: number, z0: number, z1: number) {
    const { n, cx, cy, pos, nor } = this
    const h = thick / 2
    for (let i = 0; i < n; i++) {
      const a = Math.max(0, i - 1), b = Math.min(n - 1, i + 1)
      let tx = cx[b] - cx[a], ty = cy[b] - cy[a]
      const tl = Math.hypot(tx, ty) || 1
      tx /= tl; ty /= tl
      // in-plane normal pointing away from the axis
      let nx = ty, ny = -tx
      if (nx * cx[i] + ny * cy[i] < 0) { nx = -nx; ny = -ny }
      const ox = cx[i] + nx * h, oy = cy[i] + ny * h // outer
      const ix = cx[i] - nx * h, iy = cy[i] - ny * h // inner
      // ring: [outer-top, outer-bot][outer-bot, inner-bot][inner-bot, inner-top][inner-top, outer-top]
      // "top" = z1 (towards the dial). movement → three: (x, z, −y)
      const k = i * 24
      const P = (j: number, x: number, y: number, z: number, mx: number, my: number, mz: number) => {
        pos[k + j * 3] = x; pos[k + j * 3 + 1] = z; pos[k + j * 3 + 2] = -y
        nor[k + j * 3] = mx; nor[k + j * 3 + 1] = mz; nor[k + j * 3 + 2] = -my
      }
      P(0, ox, oy, z1, nx, ny, 0); P(1, ox, oy, z0, nx, ny, 0)
      P(2, ox, oy, z0, 0, 0, -1); P(3, ix, iy, z0, 0, 0, -1)
      P(4, ix, iy, z0, -nx, -ny, 0); P(5, ix, iy, z1, -nx, -ny, 0)
      P(6, ix, iy, z1, 0, 0, 1); P(7, ox, oy, z1, 0, 0, 1)
    }
    this.posAttr.needsUpdate = true
    this.norAttr.needsUpdate = true
  }

  setBounds(r: number, z0: number, z1: number) {
    this.geometry.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, (z0 + z1) / 2, 0), Math.hypot(r, z1 - z0))
    this.geometry.boundingBox = new THREE.Box3(new THREE.Vector3(-r, z0, -r), new THREE.Vector3(r, z1, r))
  }
}

export interface HairspringParams { colletRadius: number; outerRadius: number; z: number; studAngleDeg: number; turns: number }

export class Hairspring {
  readonly geometry: THREE.BufferGeometry
  private ribbon: Ribbon
  private p: HairspringParams
  private last = NaN
  thick = 0.035
  height = 0.16

  constructor(p: HairspringParams) {
    this.p = { ...p }
    const n = Math.ceil(p.turns * 140) + 1
    this.ribbon = new Ribbon(n, true)
    this.geometry = this.ribbon.geometry
    this.ribbon.setBounds(p.outerRadius + 0.3, p.z - 0.1, p.z + 0.1)
    this.update(0, true)
  }

  setParams(p: HairspringParams) {
    if (p.turns !== this.p.turns) return // ring count is fixed at construction
    this.p = { ...p }
    this.update(this.last || 0, true)
  }

  /** @param theta balance angle (rad, movement frame) */
  update(theta: number, force = false) {
    if (!force && theta === this.last) return
    this.last = theta
    const { colletRadius: rc, outerRadius: ro, turns: N, studAngleDeg, z } = this.p
    const r = this.ribbon
    const phiOut = (studAngleDeg * Math.PI) / 180
    // unwinding (theta > 0 for a ccw spiral) lets the coils open; clamped at both ends
    const c = theta / (TAU * N)
    for (let i = 0; i < r.n; i++) {
      const s = i / (r.n - 1)
      const rr = (rc + (ro - rc) * s) * (1 + c * 4 * s * (1 - s))
      const phi = phiOut - TAU * N * (1 - s) + theta * (1 - s)
      r.cx[i] = rr * Math.cos(phi)
      r.cy[i] = rr * Math.sin(phi)
    }
    r.build(this.thick, z - this.height / 2, z + this.height / 2)
  }
}

export interface MainspringParams { arborR: number; wallR: number; z0: number; z1: number }

export class Mainspring {
  readonly geometry: THREE.BufferGeometry
  private ribbon: Ribbon
  private p: MainspringParams
  private s: Float32Array
  private rs: Float32Array
  private last = [NaN, NaN, NaN]
  private K = NaN
  thick = 0.13
  pitch = 0.136
  /** share of the free length that is wrapped round the arbor at full wind */
  fullFrac = 0.56
  private L = 0
  private Lt = 15
  private Lstack = 0

  constructor(p: MainspringParams) {
    this.p = p
    const n = 2600
    this.ribbon = new Ribbon(n, false) // cw outwards: winding (+) wraps it tighter round the arbor
    this.geometry = this.ribbon.geometry
    this.s = new Float32Array(n)
    this.rs = new Float32Array(n)
    const Rw = p.wallR - this.thick / 2
    const coils = 8
    this.Lstack = (Math.PI * (Rw * Rw - (Rw - coils * this.pitch) ** 2)) / this.pitch
    this.L = this.Lstack + this.Lt
    this.ribbon.setBounds(p.wallR, p.z0, p.z1)
  }

  /**
   * @param wound 0..1 state of wind
   * @param arbor barrel-arbor angle (rad)
   * @param barrel barrel angle (rad)
   */
  update(wound: number, arbor: number, barrel: number) {
    if (wound === this.last[0] && arbor === this.last[1] && barrel === this.last[2]) return
    this.last[0] = wound; this.last[1] = arbor; this.last[2] = barrel
    const { arborR, wallR, z0, z1 } = this.p
    const r = this.ribbon, n = r.n
    const ri = arborR + this.thick / 2, Rw = wallR - this.thick / 2
    const p = this.pitch, L = this.L, Lt = this.Lt
    const La = Math.min(1, Math.max(0, wound)) * this.fullFrac * this.Lstack // wrapped on the arbor
    const Lw = L - Lt - La // packed on the wall
    const ra = (s: number) => Math.sqrt(ri * ri + (p * s) / Math.PI)
    const rw = (s: number) => Math.sqrt(Math.max(0, Rw * Rw - (p * (L - s)) / Math.PI))
    const rA = ra(La), rW = rw(L - Lw)
    for (let i = 0; i < n; i++) {
      const s = (i / (n - 1)) * L
      let rad: number
      if (s <= La) rad = ra(s)
      else if (s >= L - Lw) rad = rw(s)
      else {
        const t = (s - La) / Lt
        const e = t * t * t * (t * (t * 6 - 15) + 10)
        rad = rA + (rW - rA) * e
      }
      this.s[i] = s
      this.rs[i] = rad
    }
    // integrate the turning angle from the outer (barrel) end inwards: φ decreases outwards
    const phi = r.cx // reuse as scratch for φ, then overwrite with x below
    phi[n - 1] = 0
    for (let i = n - 2; i >= 0; i--) {
      const ds = this.s[i + 1] - this.s[i]
      phi[i] = phi[i + 1] + ds / (0.5 * (this.rs[i] + this.rs[i + 1]))
    }
    const total = phi[0]
    // inner end hooked to the arbor, outer to the barrel (both hooks at local angle 0)
    let delta = arbor - (barrel + total)
    if (Number.isNaN(this.K)) this.K = Math.round(delta / TAU)
    delta -= this.K * TAU
    for (let i = 0; i < n; i++) {
      const s = this.s[i] / L
      const a = barrel + phi[i] + delta * (1 - s)
      const rad = this.rs[i]
      r.cx[i] = rad * Math.cos(a)
      r.cy[i] = rad * Math.sin(a)
    }
    r.build(this.thick, z0, z1)
  }
}
