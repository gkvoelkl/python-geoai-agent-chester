// The one shared selection. Sidebar, map and table read and write these fields; Svelte's
// runes make every view follow — the reason Svelte was chosen over React (Phase UI.0).

import type { Dataset, Inventory, MapEntry } from './api'

export type Selection =
  | { kind: 'dataset'; key: string }
  | { kind: 'map'; id: string }
  | null

export const ui = $state({
  inventory: null as Inventory | null,
  error: '' as string,
  selection: null as Selection,
  /** The dataset whose table is shown (the selection, or one layer of a selected map). */
  focus: null as string | null,
  /** Row index = feature id within `focus`. */
  feature: null as number | null,
  filter: '' as string,
})

export function datasetByKey(key: string | null): Dataset | undefined {
  return ui.inventory?.datasets.find((d) => d.dataset === key)
}

export function mapById(id: string): MapEntry | undefined {
  return ui.inventory?.maps.find((m) => m.id === id)
}

/** The datasets the map shows for the current selection. */
export function shownKeys(): string[] {
  const s = ui.selection
  if (!s) return []
  if (s.kind === 'dataset') return [s.key]
  return mapById(s.id)?.datasets ?? []
}

export function selectDataset(key: string) {
  ui.selection = { kind: 'dataset', key }
  ui.focus = key
  ui.feature = null
}

export function selectMap(id: string) {
  ui.selection = { kind: 'map', id }
  ui.focus = mapById(id)?.datasets[0] ?? null
  ui.feature = null
}

// One colour per layer of a map, stable by position; light enough on both basemaps.
export const PALETTE = ['#14b8a6', '#f97316', '#8b5cf6', '#eab308', '#ec4899', '#22c55e']
