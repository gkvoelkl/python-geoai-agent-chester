<script lang="ts">
  import {
    LngLatBounds, Map as MapLibre, NavigationControl, ScaleControl,
    setWorkerUrl, type GeoJSONSourceSpecification, type LngLatBoundsLike,
  } from 'maplibre-gl'
  // MapLibre 6 loads its worker as a separate ES module; Vite bundles it with its imports
  // only when asked. Without this: "Worker failed to load" and an empty grey map (2026-11-14).
  import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url'
  import { onMount } from 'svelte'
  import { api, type FeatureCollection, type RasterInfo } from './api'
  import { PALETTE, datasetByKey, shownKeys, ui } from './state.svelte'

  const DARK = window.matchMedia('(prefers-color-scheme: dark)').matches
  const STYLE = `https://tiles.openfreemap.org/styles/${DARK ? 'dark' : 'positron'}`

  let container: HTMLDivElement
  let map: MapLibre | undefined
  let ready = $state(false)
  let note = $state('')
  // MapLibre reports Multi* either singular or plural depending on the version — match both.
  const LINES = ['Polygon', 'MultiPolygon', 'LineString', 'MultiLineString']
  const cache = new globalThis.Map<string, FeatureCollection>()
  let drawn: string[] = []
  let highlighted: { source: string; id: number } | null = null

  setWorkerUrl(workerUrl)

  onMount(() => {
    map = new MapLibre({ container, style: STYLE, center: [11.4, 48.9], zoom: 5.5,
                               attributionControl: { compact: true } })
    map.addControl(new NavigationControl({ visualizePitch: true }), 'top-right')
    map.addControl(new ScaleControl({ unit: 'metric' }), 'bottom-left')
    map.on('load', () => (ready = true))
    return () => map?.remove()
  })

  function clear() {
    for (const id of drawn) {
      for (const suffix of ['-fill', '-line', '-point', '-raster']) {
        if (map!.getLayer(id + suffix)) map!.removeLayer(id + suffix)
      }
      if (map!.getSource(id)) map!.removeSource(id)
    }
    drawn = []
    highlighted = null
  }

  function addLayer(id: string, key: string, data: object, colour: string, dashed = false) {
    const m = map!
    m.addSource(id, { type: 'geojson', data: data as GeoJSONSourceSpecification['data'] })
    m.addLayer({ id: id + '-fill', type: 'fill', source: id,
                 filter: ['in', ['geometry-type'], ['literal', ['Polygon', 'MultiPolygon']]],
                 paint: { 'fill-color': colour,
                          'fill-opacity': ['case', ['boolean', ['feature-state', 'selected'], false], 0.55, 0.22] } })
    m.addLayer({ id: id + '-line', type: 'line', source: id,
                 filter: ['in', ['geometry-type'], ['literal', LINES]],
                 paint: { 'line-color': colour, 'line-width': 1.6, ...(dashed ? { 'line-dasharray': [2, 2] } : {}) } })
    m.addLayer({ id: id + '-point', type: 'circle', source: id,
                 filter: ['in', ['geometry-type'], ['literal', ['Point', 'MultiPoint']]],
                 paint: { 'circle-color': colour, 'circle-stroke-color': '#fff', 'circle-stroke-width': 1.2,
                          'circle-radius': ['case', ['boolean', ['feature-state', 'selected'], false], 9, 5.5] } })
    for (const suffix of ['-fill', '-point']) {
      m.on('click', id + suffix, (e) => {
        const f = e.features?.[0]
        if (f && typeof f.id === 'number') { ui.focus = key; ui.feature = f.id }
      })
      m.on('mouseenter', id + suffix, () => (m.getCanvas().style.cursor = 'pointer'))
      m.on('mouseleave', id + suffix, () => (m.getCanvas().style.cursor = ''))
    }
    drawn.push(id)
  }

  // The first view of a raster builds its display copy on the server (~20 s for a 630 MB
  // DEM, once); until then the outline stands in and the note says why.
  async function addRaster(id: string, key: string, bbox: [number, number, number, number] | null,
                           colour: string) {
    if (bbox) addLayer(id + '-outline', key, bboxFeature(bbox), colour, true)
    note = 'Rastervorschau wird berechnet (einmalig)…'
    let info: RasterInfo
    try { info = await api.raster(key) } catch (err) { note = String(err); return }
    if (!map || map.getSource(id)) return
    map.addSource(id, { type: 'raster', tiles: [api.tileUrl(key)], tileSize: 256,
                        minzoom: Math.max(0, info.minzoom - 4), maxzoom: info.maxzoom,
                        ...(bbox ? { bounds: bbox } : {}) })
    const below = drawn.find((d) => map!.getLayer(d + '-fill'))
    map.addLayer({ id: id + '-raster', type: 'raster', source: id, paint: { 'raster-opacity': 0.85 } },
                 below ? below + '-fill' : undefined)
    drawn.push(id)
    note = info.kind === 'rgb' ? '' :
      `Werte ${info.min.toLocaleString('de-DE')} – ${info.max.toLocaleString('de-DE')} (2.–98. Perzentil), Farbskala terrain`
  }

  function bboxFeature(b: [number, number, number, number]) {
    const [w, s, e, n] = b
    return { type: 'FeatureCollection', features: [{ type: 'Feature', properties: {},
      geometry: { type: 'Polygon', coordinates: [[[w, s], [e, s], [e, n], [w, n], [w, s]]] } }] }
  }

  async function draw(keys: string[]) {
    clear()
    note = ''
    const bounds = new LngLatBounds()
    for (const [i, key] of keys.entries()) {
      const d = datasetByKey(key)
      if (!d) continue
      const colour = PALETTE[i % PALETTE.length]
      if (d.extent_wgs84) bounds.extend(d.extent_wgs84 as LngLatBoundsLike)
      if (d.kind === 'raster') {
        await addRaster(`ds${i}`, key, d.extent_wgs84, colour)
        if (keys !== currentKeys) return
        continue
      }
      let fc = cache.get(key)
      if (!fc) {
        try { fc = await api.geojson(key) } catch (err) { note = String(err); continue }
        cache.set(key, fc)
      }
      if (keys !== currentKeys) return // a newer selection won the race
      addLayer(`ds${i}`, key, fc, colour)
      if (fc.truncated) note = `${d.name}: ${fc.features.length} von ${fc.total} Objekten gezeigt.`
    }
    if (!bounds.isEmpty()) map!.fitBounds(bounds, { padding: 60, maxZoom: 16, duration: 700 })
  }

  let currentKeys: string[] = []
  $effect(() => {
    const keys = shownKeys()
    if (!ready) return
    currentKeys = keys
    draw(keys)
  })

  // The selected row lights its feature, wherever the selection came from.
  $effect(() => {
    const focus = ui.focus, feature = ui.feature
    if (!ready || !map) return
    if (highlighted && map.getSource(highlighted.source)) {
      map.setFeatureState(highlighted, { selected: false })
    }
    highlighted = null
    const i = shownKeys().indexOf(focus ?? '')
    if (i < 0 || feature === null || !map.getSource(`ds${i}`)) return
    highlighted = { source: `ds${i}`, id: feature }
    map.setFeatureState(highlighted, { selected: true })
  })
</script>

<div class="relative h-full w-full">
  <div bind:this={container} class="h-full w-full"></div>
  {#if note}
    <div class="absolute left-3 top-3 rounded-md bg-panel/90 px-3 py-1.5 text-xs text-muted shadow">{note}</div>
  {/if}
  {#if shownKeys().length > 1}
    <div class="absolute bottom-8 right-3 rounded-md bg-panel/90 px-3 py-2 text-xs shadow">
      {#each shownKeys() as key, i (key)}
        <div class="flex items-center gap-2 py-0.5">
          <span class="h-2.5 w-2.5 rounded-sm" style="background:{PALETTE[i % PALETTE.length]}"></span>
          {datasetByKey(key)?.name ?? key}
        </div>
      {/each}
    </div>
  {/if}
</div>
