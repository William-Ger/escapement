import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'
import { stage } from '@/state/stage'
import { CALIBRE } from '@/calibre'

document.title = CALIBRE.title

// dev-only handle for automated checks: read `window.__stage.target`
if (import.meta.env.DEV) (window as unknown as { __stage: typeof stage }).__stage = stage

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
