import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'
import { stage } from '@/state/stage'

// dev-only handle for automated checks: read `window.__stage.target`
if (import.meta.env.DEV) (window as unknown as { __stage: typeof stage }).__stage = stage

// The prerendered article (scripts/prerender.mjs) stays in the document for search engines and
// for readers without scripts; with the app running it sits behind the canvas, so take it out of
// the tab order and the accessibility tree, where it would repeat the story.
const seo = document.getElementById('seo')
if (seo) { seo.inert = true; seo.setAttribute('aria-hidden', 'true') }

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
