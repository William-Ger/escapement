/** The page's one Lenis instance (absent when the reader prefers reduced motion). */
import Lenis from 'lenis'

let lenis: Lenis | null = null

export function startLenis(reduced: boolean) {
  if (reduced || lenis) return lenis
  lenis = new Lenis({ autoRaf: true, lerp: 0.085, wheelMultiplier: 0.9, touchMultiplier: 1.2 })
  return lenis
}

export function stopLenis() {
  lenis?.destroy()
  lenis = null
}

export const getLenis = () => lenis

export function scrollToY(y: number, immediate = false) {
  if (lenis) lenis.scrollTo(y, { immediate, force: true, duration: immediate ? 0 : 1.6 })
  else window.scrollTo({ top: y, behavior: immediate ? 'instant' : 'smooth' })
}

/** Freeze or release page scrolling (loading, explore mode). */
export function lockScroll(locked: boolean) {
  document.documentElement.classList.toggle('locked', locked)
  if (!lenis) return
  if (locked) lenis.stop()
  else lenis.start()
}
