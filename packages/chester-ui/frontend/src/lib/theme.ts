// Light or dark: the system's choice unless the user picked one (header toggle, kept in
// localStorage, or `?theme=dark|light` for a test). Read once at start — the map style and
// the graph pick their colours at mount, so a change reloads the page.

export type Theme = 'system' | 'light' | 'dark'

export function chosen(): Theme {
  const param = new URLSearchParams(location.search).get('theme')
  if (param === 'light' || param === 'dark') return param
  try {
    const stored = localStorage.getItem('chester-theme')
    return stored === 'light' || stored === 'dark' ? stored : 'system'
  } catch {
    return 'system'
  }
}

export const DARK = chosen() === 'dark' ||
  (chosen() === 'system' && window.matchMedia('(prefers-color-scheme: dark)').matches)

export function apply() {
  document.documentElement.dataset.theme = DARK ? 'dark' : 'light'
}

export function choose(theme: Theme) {
  try {
    if (theme === 'system') localStorage.removeItem('chester-theme')
    else localStorage.setItem('chester-theme', theme)
  } catch { /* private mode: the choice lasts until reload */ }
  const url = new URL(location.href)
  url.searchParams.delete('theme')
  location.replace(url)
}
