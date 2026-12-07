import { WatchCanvas } from '@/three/WatchCanvas'
import { Experience } from '@/story/Experience'

/** The canvas is fixed behind everything; the story/UI layer scrolls over it. */
export default function App() {
  return (
    <>
      <WatchCanvas />
      <Experience />
    </>
  )
}
