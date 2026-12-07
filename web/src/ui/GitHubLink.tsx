import { cn } from '@/ui/lib/utils'
import { CALIBRE, CALIBRES } from '@/calibre'

export const REPO_URL = 'https://github.com/William-Ger/escapement'

export function GitHubMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 16 16" aria-hidden className={className} fill="currentColor">
      <path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27s1.36.09 2 .27c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z" />
    </svg>
  )
}

/** Header link to the source and the Blender model. Label collapses to the mark on narrow screens. */
export function GitHubLink({ className }: { className?: string }) {
  return (
    <a
      href={REPO_URL}
      target="_blank"
      rel="noreferrer"
      aria-label="Source and Blender model on GitHub"
      className={cn(
        'pointer-events-auto inline-flex shrink-0 items-center gap-2 border border-hairline px-3 py-2 font-mono text-[0.68rem] uppercase tracking-[0.16em] text-ivory-dim transition-colors hover:border-brass/60 hover:text-ivory max-md:px-2.5 max-md:py-1.5',
        className,
      )}
    >
      <GitHubMark className="size-3.5" />
      <span className="max-md:hidden">GitHub</span>
    </a>
  )
}

/** The other calibre's page (a full page load), styled like the GitHub link. */
export function CalibreLink({ className }: { className?: string }) {
  const o = CALIBRE.other
  const code = Object.values(CALIBRES).find((c) => c.path === o.path)?.code ?? o.label
  return (
    <a
      href={o.path}
      aria-label={o.cta}
      title={o.cta}
      className={cn(
        'pointer-events-auto inline-flex shrink-0 items-center gap-2 border border-hairline px-3 py-2 font-mono text-[0.68rem] uppercase tracking-[0.16em] text-ivory-dim transition-colors hover:border-brass/60 hover:text-ivory max-md:px-2.5 max-md:py-1.5',
        className,
      )}
    >
      <span className="max-md:hidden">{o.label}</span>
      <span className="md:hidden">{code}</span>
    </a>
  )
}
