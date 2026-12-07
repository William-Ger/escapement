import { useSyncExternalStore } from 'react'
import { isNarrow } from './adapt'

const subscribe = (cb: () => void) => {
  window.addEventListener('resize', cb)
  return () => window.removeEventListener('resize', cb)
}

/** True on phones / portrait viewports, where the copy moves into a bottom sheet. */
export const useNarrow = () => useSyncExternalStore(subscribe, () => isNarrow(), () => false)
