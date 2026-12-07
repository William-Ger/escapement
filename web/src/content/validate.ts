/** Dev-time checks on the story data: every part id referenced exists and has copy. */
import { PART_BY_ID, PARTS } from '@/data/parts'
import { BEATS } from './chapters'
import { PART_COPY } from './parts'

if (import.meta.env.DEV) {
  const bad = new Set<string>()
  BEATS.forEach((b, i) => {
    for (const id of b.pose.focus) if (!PART_BY_ID[id]) bad.add(`beat ${i} focus: ${id}`)
    for (const l of b.pose.labels) if (!PART_BY_ID[l.part]) bad.add(`beat ${i} label: ${l.part}`)
    if (b.live) for (const l of b.live(b.pose)) if (!PART_BY_ID[l.part]) bad.add(`beat ${i} live label: ${l.part}`)
    if (!(b.pose.timeScale > 0)) bad.add(`beat ${i}: timeScale must be > 0`)
  })
  for (const p of PARTS) if (!PART_COPY[p.id]) bad.add(`no copy for part ${p.id}`)
  if (bad.size) console.warn('[content] story data problems:\n' + [...bad].join('\n'))
}
