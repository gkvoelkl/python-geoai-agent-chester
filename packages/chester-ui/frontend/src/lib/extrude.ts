// The 3D view (2026-11-15): the same map, tilted, with every polygon that has a height
// column raised to its height — LoD2 buildings by `measured_height`, OSM by `height`. No
// height column, no invented one: the layer stays flat and the note says so.

import type { Map as MapLibre } from 'maplibre-gl'
import type { FeatureCollection } from './api'

/** The camera of the 3D view; `fitBounds` takes it too, so a new selection lands tilted. */
export const TILT = { pitch: 60, bearing: -20 }

export interface Drawn { id: string; colour: unknown; fc: FeatureCollection }

/** Preferred names first; then any numeric column whose name says height. */
const KNOWN = ['measured_height', 'height', 'hoehe_m', 'hoehe', 'höhe', 'building:height', 'h_m']

export function heightColumn(fc: FeatureCollection): string | null {
  const props = fc.features.find((f) => f.properties)?.properties ?? {}
  const numeric = (k: string) => fc.features.some((f) => Number.isFinite(Number(f.properties?.[k])) &&
                                                     f.properties?.[k] !== null && f.properties?.[k] !== '')
  for (const k of KNOWN) if (k in props && numeric(k)) return k
  return Object.keys(props).find((k) => /height|h(o|ö)he/i.test(k) && numeric(k)) ?? null
}

const POLYGONS = ['in', ['geometry-type'], ['literal', ['Polygon', 'MultiPolygon']]]

/** Raise (on=true) or flatten the drawn layers; the message for the map's note, or ''.
 *  ``shells`` are GML ids drawn as LoD2 shells already — their footprints stay down. */
export function apply3d(map: MapLibre, layers: Drawn[], on: boolean, move = true,
                        shells: Set<string> = new Set()): string {
  for (const { id } of layers) {
    if (map.getLayer(id + '-extrude')) map.removeLayer(id + '-extrude')
    for (const s of ['-fill', '-line', '-centre']) {
      if (map.getLayer(id + s)) map.setLayoutProperty(id + s, 'visibility', on ? 'none' : 'visible')
    }
  }
  if (!on) {
    for (const { id } of layers) {
      for (const s of ['-fill', '-line', '-centre']) if (map.getLayer(id + s)) map.setLayoutProperty(id + s, 'visibility', 'visible')
    }
    if (move) map.easeTo({ pitch: 0, bearing: 0, duration: 600 })
    return ''
  }
  let raised = 0
  let boxes = 0 // footprints raised as boxes — no shell for them
  const columns = new Set<string>()
  for (const { id, colour, fc } of layers) {
    const column = heightColumn(fc)
    if (!column || !map.getSource(id)) {
      for (const s of ['-fill', '-line', '-centre']) if (map.getLayer(id + s)) map.setLayoutProperty(id + s, 'visibility', 'visible')
      continue
    }
    raised += 1
    columns.add(column)
    boxes += fc.features.filter((f) => /Polygon/.test(String((f.geometry as { type?: string })?.type)) &&
                                       !shells.has(String(f.properties?.gml_id))).length
    map.addLayer({
      id: id + '-extrude', type: 'fill-extrusion', source: id,
      filter: (shells.size ? ['all', POLYGONS, ['!', ['in', ['to-string', ['get', 'gml_id']],
                                                      ['literal', [...shells]]]]] : POLYGONS) as never,
      paint: {
        'fill-extrusion-color': ['case', ['boolean', ['feature-state', 'selected'], false],
                                 '#facc15', colour as string] as never,
        'fill-extrusion-height': ['coalesce', ['to-number', ['get', column]], 0],
        'fill-extrusion-base': 0,
        'fill-extrusion-opacity': 0.88,
      },
    })
  }
  if (move) map.easeTo({ pitch: TILT.pitch, bearing: TILT.bearing, duration: 800 })
  if (boxes) {
    return `${boxes} ${shells.size ? 'weitere ' : ''}Gebäude als Quader aus ${[...columns].join(', ')}` +
           (shells.size ? ' — für sie liegt kein LoD2-Modell im Cache' : ' — kein LoD2-Modell im Cache, nur Grundriss und Höhe')
  }
  if (raised || shells.size) return ''
  return '3D: keine Ebene mit Höhenspalte (z. B. measured_height, height) und kein LoD2-Modell — alles bleibt flach.'
}
