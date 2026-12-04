import type { Settings } from './api'

export function applyTheme(p: Settings['preferences']) {
  const root = document.documentElement
  root.dataset.theme = p.theme
  root.style.setProperty('--accent', p.accent)
  root.style.setProperty('--sidebar', p.sidebar)
}
