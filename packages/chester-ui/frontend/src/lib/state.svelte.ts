// The one shared selection. Sidebar, map and table read and write these fields; Svelte's
// runes make every view follow — the reason Svelte was chosen over React (Phase UI.0).

import type { Dataset, Inventory, MapEntry } from './api'

export type Selection =
  | { kind: 'dataset'; key: string }
  | { kind: 'map'; id: string }
  | { kind: 'prompt'; id: string; only?: string[] }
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
  tab: 'data' as 'data' | 'prompts',
  view: 'map' as 'map' | '3d' | 'table' | 'graph',
  /** Hillshade over single-band rasters (DEMs) — on by default, relief reads at once. */
  shade: true,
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
  if (s.kind === 'prompt') return s.only ?? promptKeys(s.id)
  return mapById(s.id)?.datasets ?? []
}

/** A prompt's data: what it computed first, then what it fetched or read. */
export function promptKeys(id: string): string[] {
  const mine = (ui.inventory?.datasets ?? []).filter((d) => d.prompts.includes(id))
  return [...mine.filter((d) => d.role === 'output'), ...mine.filter((d) => d.role !== 'output')]
    .map((d) => d.dataset)
}

export function promptsNewestFirst() {
  return Object.values(ui.inventory?.prompts ?? {}).sort((a, b) => b.ts.localeCompare(a.ts))
}

export function selectPrompt(id: string) {
  ui.selection = { kind: 'prompt', id }
  ui.focus = promptKeys(id)[0] ?? null
  ui.feature = null
}

/** The last step's outputs of a prompt — what the run ended with, not every by-product.
 *  A split writes points and polygons at once; showing only the last file hid the points
 *  (2026-11-15: the supermarkets' polygons were on the map, the 32 points were not). */
export function selectLastOutputs(id: string) {
  const outs = (ui.inventory?.edges ?? []).filter((e) => e.prompt === id && e.role === 'output')
  if (!outs.length) return selectPrompt(id)
  const tool = outs[outs.length - 1].tool
  let start = outs.length - 1
  while (start > 0 && outs[start - 1].tool === tool) start--
  const only = outs.slice(start).map((e) => e.dataset)
  ui.selection = { kind: 'prompt', id, only }
  ui.focus = only[0]
  ui.feature = null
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
