// The widths of the three columns — list | chat | views — set by dragging the two borders.
// The list and the chat have a width in pixels; the views take what is left. Kept in
// localStorage per viewer; a double click on a border restores the default.

const KEY = 'chester-columns'
const DEFAULT = { list: 340, chat: 480 }
const MIN = { list: 200, chat: 320, views: 360 }

function stored(): typeof DEFAULT {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) ?? 'null')
    if (typeof saved?.list === 'number' && typeof saved?.chat === 'number') return saved
  } catch { /* private mode or a broken entry: the default */ }
  return { ...DEFAULT }
}

export const columns = $state(stored())

function save() {
  try { localStorage.setItem(KEY, JSON.stringify(columns)) } catch { /* not kept, still works */ }
}

/** Keep every column usable for the current window width. */
function clamp(total: number) {
  columns.list = Math.max(MIN.list, Math.min(columns.list, total - MIN.chat - MIN.views))
  columns.chat = Math.max(MIN.chat, Math.min(columns.chat, total - columns.list - MIN.views))
}

/** Pointer handler for a border: `which` is the column whose right edge it is. */
export function drag(which: 'list' | 'chat', e: PointerEvent) {
  e.preventDefault()
  const handle = e.currentTarget as HTMLElement
  handle.setPointerCapture(e.pointerId)
  const startX = e.clientX
  const start = columns[which]
  document.body.style.userSelect = 'none'
  document.body.style.cursor = 'col-resize'
  const move = (m: PointerEvent) => {
    columns[which] = start + m.clientX - startX
    clamp(window.innerWidth)
  }
  const up = () => {
    handle.removeEventListener('pointermove', move)
    handle.removeEventListener('pointerup', up)
    document.body.style.userSelect = ''
    document.body.style.cursor = ''
    save()
  }
  handle.addEventListener('pointermove', move)
  handle.addEventListener('pointerup', up)
}

export function reset(which: 'list' | 'chat') {
  columns[which] = DEFAULT[which]
  clamp(window.innerWidth)
  save()
}

/** A narrower window must not squeeze the views below their minimum. */
export function fitWindow() {
  clamp(window.innerWidth)
}
