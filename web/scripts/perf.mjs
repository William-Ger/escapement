#!/usr/bin/env node
/**
 * Live A/B of render stages at a pinned pixel ratio: one page load, each variant measured in
 * interleaved rounds so thermal drift hits them all alike.
 *   node scripts/perf.mjs [--dpr 2] [--pose '<json>'] [--secs 2.5] [--rounds 3]
 * Variants are JS snippets run in the page with `e` = window.__watch.engine (gl, scene, post).
 */
import { chromium } from 'playwright'
const args = process.argv.slice(2)
const opt = (k, d) => { const i = args.indexOf(`--${k}`); return i >= 0 ? args[i + 1] : d }
const DPR = Number(opt('dpr', 2)), secs = Number(opt('secs', 2.5)), rounds = Number(opt('rounds', 3))
const pose = JSON.parse(opt('pose', '{}'))
const VAR = JSON.parse(opt('variants', 'null')) ?? {
  base: '',
  nodof: 'e.post.dofPass.enabled=false',
  noao: 'e.post.ao.enabled=false',
  noshadow: 'e.gl.shadowMap.enabled=false; e.scene.traverse(o=>{if(o.material)o.material.needsUpdate=true})',
  trans50: 'e.gl.transmissionResolutionScale=0.5',
}
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--ignore-gpu-blocklist', '--enable-gpu-rasterization', '--use-angle=metal', '--disable-frame-rate-limit', '--disable-gpu-vsync'] })
const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: DPR })
const seen = new Set()
page.on('pageerror', (e) => { if (!seen.has(e.message)) { seen.add(e.message); console.log('[pageerror]', e.message) } })
await page.goto(`http://127.0.0.1:5183/?dpr=${DPR}`)
await page.waitForFunction(() => window.__watch?.telemetry?.loaded === 1, null, { timeout: 180000 })
await page.addStyleTag({ content: 'body *{visibility:hidden!important} [data-engine],[data-engine] *{visibility:visible!important}' })
await page.evaluate((p) => {
  const w = window.__watch
  const merge = (a, b) => { if (b === null || typeof b !== 'object' || Array.isArray(b)) return b; const o = { ...a }; for (const k of Object.keys(b)) o[k] = merge(a?.[k], b[k]); return o }
  w.engine.override = merge(w.defaultPose(), p)
}, pose)
await page.waitForTimeout(4000)
const measure = () => page.evaluate((secs) => new Promise((res) => {
  const ts = []; let last = performance.now(); const s = last
  const f = (now) => { ts.push(now - last); last = now; if (now - s < secs * 1000) requestAnimationFrame(f); else { ts.sort((a, b) => a - b); res(ts[Math.floor(ts.length / 2)]) } }
  requestAnimationFrame(f)
}), secs)
// state snapshot / restore so variants do not leak into each other
const snap = `window.__r=()=>{const e=window.__watch.engine;e.post.ao.enabled=true;e.gl.transmissionResolutionScale=window.__t0??1;if(!e.gl.shadowMap.enabled){e.gl.shadowMap.enabled=true;e.scene.traverse(o=>{if(o.material)o.material.needsUpdate=true})}}`
await page.evaluate(snap)
const dofOn = await page.evaluate(() => window.__watch.engine.post.dofPass.enabled)
const res = {}
for (let r = 0; r < rounds; r++) for (const [k, js] of Object.entries(VAR)) {
  await page.evaluate(([js, dofOn]) => { window.__r(); const e = window.__watch.engine; e.post.dofPass.enabled = dofOn; new Function('e', js)(e) }, [js, dofOn])
  await page.waitForTimeout(700)
  ;(res[k] ??= []).push(await measure())
}
for (const [k, v] of Object.entries(res)) { const m = v.slice().sort((a, b) => a - b)[Math.floor(v.length / 2)]; console.log(k.padEnd(12), `${m.toFixed(1)} ms  ${(1000 / m).toFixed(0)} fps   [${v.map((x) => x.toFixed(1)).join(' ')}]`) }
await browser.close()
