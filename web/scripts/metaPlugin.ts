/**
 * Serves spec/meta/*.json at /meta/<name>.json plus two manifests, so the engine never requests a
 * file that does not exist (a 404 is a console error; Vite's SPA fallback answers 200 index.html):
 *   /meta/index.json   { files: ["escapement.json", ...] }
 *   /parts/index.json  { files: ["barrel", ...], bytes: { barrel: 123 } }
 * Live in dev (files may arrive while the server runs); emitted into the build.
 */
import fs from 'node:fs'
import path from 'node:path'
import type { Plugin } from 'vite'

export function metaPlugin(root: string): Plugin {
  const metaDir = path.resolve(root, '../spec/meta')
  const partsDir = path.resolve(root, 'public/parts')
  const metaList = () => (fs.existsSync(metaDir) ? fs.readdirSync(metaDir).filter((f) => f.endsWith('.json')).sort() : [])
  const partsIndex = () => {
    const files: string[] = []
    const bytes: Record<string, number> = {}
    if (fs.existsSync(partsDir)) for (const f of fs.readdirSync(partsDir)) {
      if (!f.endsWith('.glb')) continue
      const st = fs.statSync(path.join(partsDir, f))
      if (st.size < 64) continue
      const id = f.slice(0, -4)
      files.push(id)
      bytes[id] = st.size
    }
    return { files: files.sort(), bytes }
  }
  const json = (res: { setHeader: (k: string, v: string) => void; end: (b: string) => void }, body: unknown) => {
    res.setHeader('Content-Type', 'application/json')
    res.setHeader('Cache-Control', 'no-store')
    res.end(typeof body === 'string' ? body : JSON.stringify(body))
  }
  return {
    name: 'escapement-meta',
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        const url = (req.url ?? '').split('?')[0]
        if (url === '/meta/index.json') return json(res, { files: metaList() })
        if (url === '/parts/index.json') return json(res, partsIndex())
        const m = /^\/meta\/([\w.-]+\.json)$/.exec(url)
        if (m && metaList().includes(m[1])) return json(res, fs.readFileSync(path.join(metaDir, m[1]), 'utf8'))
        next()
      })
    },
    generateBundle() {
      const files = metaList()
      this.emitFile({ type: 'asset', fileName: 'meta/index.json', source: JSON.stringify({ files }) })
      for (const f of files) this.emitFile({ type: 'asset', fileName: `meta/${f}`, source: fs.readFileSync(path.join(metaDir, f), 'utf8') })
      this.emitFile({ type: 'asset', fileName: 'parts/index.json', source: JSON.stringify(partsIndex()) })
    },
  }
}
