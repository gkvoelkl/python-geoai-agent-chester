// Colour a layer the way Chester's `render_map` did: same column, same mapclassify breaks
// (computed server-side, `/api/classes`), the same named colour map. Matplotlib names
// (`YlOrRd`, `viridis`, `Blues_r`) are matched to d3's interpolators case-insensitively.

import * as chromatic from 'd3-scale-chromatic'
import type { Classes } from './api'

type Interpolator = (t: number) => string

function interpolator(cmap: string): { fn: Interpolator; reversed: boolean } {
  const reversed = cmap.endsWith('_r')
  const name = `interpolate${reversed ? cmap.slice(0, -2) : cmap}`.toLowerCase()
  const key = Object.keys(chromatic).find((k) => k.toLowerCase() === name)
  const fn = (key ? chromatic[key as keyof typeof chromatic] : chromatic.interpolateYlOrRd) as Interpolator
  return { fn, reversed }
}

export function colours(cmap: string, n: number): string[] {
  const { fn, reversed } = interpolator(cmap)
  // Start a little in, so the lowest class is not near-white on a light basemap.
  const out = Array.from({ length: n }, (_, i) => fn(0.15 + (0.85 * i) / Math.max(1, n - 1)))
  return reversed ? out.reverse() : out
}

/** A MapLibre `step` expression: class i holds values up to and including bins[i]. */
export function stepExpression(c: Classes, palette: string[]): unknown[] {
  const expr: unknown[] = ['step', ['to-number', ['get', c.column], c.min], palette[0]]
  c.bins.slice(0, -1).forEach((b, i) => expr.push(b + 1e-9, palette[i + 1]))
  return expr
}

export function legendRows(c: Classes, palette: string[]): { colour: string; label: string }[] {
  const fmt = (v: number) => v.toLocaleString('de-DE', { maximumFractionDigits: 1 })
  return c.bins.map((b, i) => ({ colour: palette[i], label: `${fmt(i ? c.bins[i - 1] : c.min)} – ${fmt(b)}` }))
}
