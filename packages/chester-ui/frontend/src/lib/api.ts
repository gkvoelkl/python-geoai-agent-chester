// The JSON the FastAPI side serves (`chester/ui/data.py`). Kept by hand while the surface is
// three routes; `openapi-typescript` takes over once it grows (Phase UI.0).

export type Role = 'input' | 'output' | null

export interface Dataset {
  dataset: string
  name: string
  path: string
  layer: string | null
  kind: 'vector' | 'raster'
  geometry_type: string | null
  crs: string | null
  crs_warning: string | null
  features: number | null
  size: [number, number] | null
  extent_wgs84: [number, number, number, number] | null
  size_bytes: number
  source: string
  query: string | null
  licence: string | null
  created: string
  last_used: string
  expires: string
  role: Role
  prompts: string[]
  tool: string | null
}

export interface MapStyle {
  column: string
  scheme: string
  k: number
  cmap: string
}

export interface MapEntry {
  id: string
  name: string
  prompt: string
  datasets: string[]
  style: MapStyle | null
  /** A team map: its layers are this run's data, not read from the render_map call. */
  layers_inferred?: boolean
}

export interface Classes {
  column: string
  scheme: string
  min: number
  bins: number[]
}

export interface Prompt {
  id: string
  ts: string
  text: string
  agent: string
  model: string
  answer?: string
  programs?: string[]
}

export interface Edge {
  prompt: string
  dataset: string
  role: 'input' | 'output'
  tool: string
}

export interface Inventory {
  datasets: Dataset[]
  maps: MapEntry[]
  prompts: Record<string, Prompt>
  edges: Edge[]
}

export interface FeatureCollection {
  type: 'FeatureCollection'
  features: { id: number; type: 'Feature'; geometry: unknown; properties: Record<string, unknown> }[]
  total: number
  truncated: boolean
}

export interface RasterInfo {
  kind: 'single' | 'rgb'
  min: number
  max: number
  minzoom: number
  maxzoom: number
}

export interface Table {
  columns: string[]
  rows: ({ _id: number } & Record<string, unknown>)[]
  total: number
  offset: number
}

async function get<T>(path: string, params: Record<string, string> = {}): Promise<T> {
  const query = new URLSearchParams(params).toString()
  const res = await fetch(query ? `${path}?${query}` : path)
  if (!res.ok) throw new Error(`${res.status}: ${(await res.json()).detail ?? res.statusText}`)
  return res.json() as Promise<T>
}

/** The dataset's file as it lies in the cache (a shapefile as a zip). */
export const downloadUrl = (key: string) => `/api/download?key=${encodeURIComponent(key)}`

export const api = {
  inventory: () => get<Inventory>('/api/inventory'),
  geojson: (key: string) => get<FeatureCollection>('/api/geojson', { key }),
  table: (key: string) => get<Table>('/api/table', { key }),
  raster: (key: string) => get<RasterInfo>('/api/raster', { key }),
  value: (key: string, lon: number, lat: number) =>
    get<{ values: number[] }>('/api/value', { key, lon: String(lon), lat: String(lat) }),
  classes: (key: string, s: MapStyle) =>
    get<Classes | null>('/api/classes', { key, column: s.column, scheme: s.scheme, k: String(s.k) }),
  tileUrl: (key: string, shade = false) =>
    `${location.origin}/api/tiles/{z}/{x}/{y}.png?key=${encodeURIComponent(key)}${shade ? '&shade=1' : ''}`,
}
