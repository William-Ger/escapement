#!/usr/bin/env node
/**
 * Dump the assembled pose from the running engine → blender/assembly.json, the input of
 * blender/build_blend.py: for every part its placement (4×4, three.js coords, relative to the
 * mainplate = movement frame) and registry entry, plus the two procedural springs as meshes.
 *   node scripts/dump-pose.mjs [--t 0] [--path /tourbillon]   (the tourbillon writes assembly.g02.json)      (dev server on 127.0.0.1:5183)
 */
import { chromium } from 'playwright'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
const args = process.argv.slice(2)
const t = Number(args[args.indexOf('--t') + 1] ?? 0) || 0
const pi = args.indexOf('--path')
const pagePath = pi >= 0 ? args[pi + 1] : '/'
const out = path.resolve(path.dirname(fileURLToPath(import.meta.url)), pagePath === '/' ? '../../blender/assembly.json' : '../../blender/assembly.g02.json')
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--ignore-gpu-blocklist', '--use-angle=metal'] })
const page = await browser.newPage({ viewport: { width: 800, height: 600 } })
await page.goto(`http://127.0.0.1:5183${pagePath}?dpr=1`)
await page.waitForFunction(() => window.__watch?.telemetry?.loaded === 1, null, { timeout: 180000 })
await page.evaluate((t) => { const w = window.__watch; w.engine.override = w.defaultPose(); w.engine.pin(t) }, t)
await page.waitForTimeout(4000)
const data = await page.evaluate(() => {
  const e = window.__watch.engine
  const P = e.parts
  const ref = P.byId.get('mainplate').meshes[0]
  ref.updateWorldMatrix(true, false)
  const inv = ref.matrixWorld.clone().invert()
  const r = (x) => Math.round(x * 1e5) / 1e5
  const parts = P.parts.map((n) => {
    const m = n.meshes[0]
    m.updateWorldMatrix(true, false)
    const rel = inv.clone().multiply(m.matrixWorld)
    const o = { id: n.def.id, file: n.def.file ? (n.file ?? n.def.file) : null, label: n.def.label, group: n.def.group, motion: n.def.motion, lift: n.def.lift, slideX: n.def.slideX ?? 0, matrix: rel.elements.map(r) }
    if (!n.def.file) {
      const g = m.geometry
      o.positions = Array.from(g.getAttribute('position').array, r)
      o.index = Array.from(g.index.array)
    }
    return o
  })
  return { units: 'mm', coords: 'three.js Y-up: (x, y, z) = movement (x, z, -y); matrices column-major', parts }
})
fs.writeFileSync(out, JSON.stringify(data))
console.log(`${data.parts.length} parts → ${out} (${(fs.statSync(out).size / 1024).toFixed(0)} kB)`)
await browser.close()
