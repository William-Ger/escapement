/**
 * Serves spec/meta/*.json at /meta/<name>.json plus two manifests, so the engine never requests a
 * file that does not exist (a 404 is a console error; Vite's SPA fallback answers 200 index.html):
 *   /meta/index.json   { files: ["escapement.json", ..., "g02/cage.json"] }
 *   /parts/index.json  { files: ["barrel", ..., "g02/fourth_wheel"], bytes: { barrel: 123 } }
 * Calibre sub-folders (spec/meta/g02/, public/parts/g02/) are listed as "g02/<name>" and served at
 * /meta/g02/<name>.json (parts are plain public files). Live in dev (files may arrive while the
 * server runs); emitted into the build.
 */
import fs from 'node:fs'
import path from 'node:path'
import type { Plugin } from 'vite'

/** calibre sub-folders scanned one level deep */
const SUBDIRS = ['g02']

export function metaPlugin(root: string): Plugin {
  const metaDir = path.resolve(root, '../spec/meta')
  const partsDir = path.resolve(root, 'public/parts')
  const listDir = (dir: string, ext: string) => (fs.existsSync(dir) ? fs.readdirSync(dir).filter((f) => f.endsWith(ext)).sort() : [])
  const metaList = () => [
    ...listDir(metaDir, '.json'),
    ...SUBDIRS.flatMap((d) => listDir(path.join(metaDir, d), '.json').map((f) => `${d}/${f}`)),
  ]
  const partsIndex = () => {
    const files: string[] = []
    const bytes: Record<string, number> = {}
    for (const sub of ['', ...SUBDIRS]) {
      const dir = path.join(partsDir, sub)
      for (const f of listDir(dir, '.glb')) {
        const st = fs.statSync(path.join(dir, f))
        if (st.size < 64) continue
        const id = (sub ? `${sub}/` : '') + f.slice(0, -4)
        files.push(id)
        bytes[id] = st.size
      }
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
        const m = /^\/meta\/((?:[\w-]+\/)?[\w.-]+\.json)$/.exec(url)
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
