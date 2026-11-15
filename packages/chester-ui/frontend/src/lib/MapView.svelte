<script lang="ts">
  import {
    LngLatBounds, Map as MapLibre, NavigationControl, ScaleControl,
    setWorkerUrl, type GeoJSONSourceSpecification, type LngLatBoundsLike,
  } from 'maplibre-gl'
  // MapLibre 6 loads its worker as a separate ES module; Vite bundles it with its imports
  // only when asked. Without this: "Worker failed to load" and an empty grey map (2026-11-14).
  import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url'
  import { onMount } from 'svelte'
  import { api, type FeatureCollection, type MapStyle, type RasterInfo } from './api'
  import { colours, legendRows, stepExpression } from './choropleth'
  import { PALETTE, datasetByKey, mapById, shownKeys, ui } from './state.svelte'

  const DARK = window.matchMedia('(prefers-color-scheme: dark)').matches
  const STYLE = `https://tiles.openfreemap.org/styles/${DARK ? 'dark' : 'positron'}`

  let container: HTMLDivElement
  let map: MapLibre | undefined
  let ready = $state(false)
  let singleBand = $state(false)
  // The value under the cursor, for the raster on show — read from the original file.
  let probe = $state<{ name: string; text: string } | null>(null)
  let probeAt = 0
  let legend = $state<{ title: string; rows: { colour: string; label: string }[] } | null>(null)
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
    map.on('mousemove', (e) => {
      const key = shownKeys().find((k) => datasetByKey(k)?.kind === 'raster')
      const now = Date.now()
      if (!key || now - probeAt < 120) return
      probeAt = now
      api.value(key, e.lngLat.lng, e.lngLat.lat).then((r) => {
        const fmt = (v: number) => v.toLocaleString('de-DE', { maximumFractionDigits: 2 })
        probe = { name: datasetByKey(key)?.name ?? key,
                  text: r.values.length ? r.values.map(fmt).join(' · ') : 'kein Wert' }
      }, () => (probe = null))
    })
    map.on('mouseout', () => (probe = null))
    // MapLibre follows window resizes only. The header above the map changes height with the
    // selection (a prompt adds a line), and a stale canvas size put fitBounds beside the data —
    // an empty map at 50 m scale (2026-11-14). Watch the container instead.
    const resize = new ResizeObserver(() => map?.resize())
    resize.observe(container)
    return () => { resize.disconnect(); map?.remove() }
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

  function addLayer(id: string, key: string, data: object, colour: unknown, dashed = false) {
    const m = map!
    m.addSource(id, { type: 'geojson', data: data as GeoJSONSourceSpecification['data'] })
    m.addLayer({ id: id + '-fill', type: 'fill', source: id,
                 filter: ['in', ['geometry-type'], ['literal', ['Polygon', 'MultiPolygon']]],
                 paint: { 'fill-color': colour as string,
                          'fill-opacity': ['case', ['boolean', ['feature-state', 'selected'], false],
                                           0.85, typeof colour === 'string' ? 0.22 : 0.65] } })
    m.addLayer({ id: id + '-line', type: 'line', source: id,
                 filter: ['in', ['geometry-type'], ['literal', LINES]],
                 paint: { 'line-color': typeof colour === 'string' ? colour : '#555', 'line-width': 1.6, ...(dashed ? { 'line-dasharray': [2, 2] } : {}) } })
    m.addLayer({ id: id + '-point', type: 'circle', source: id,
                 filter: ['in', ['geometry-type'], ['literal', ['Point', 'MultiPoint']]],
                 paint: { 'circle-color': colour as string, 'circle-stroke-color': '#fff', 'circle-stroke-width': 1.2,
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
    singleBand = info.kind === 'single'
    map.addSource(id, { type: 'raster', tiles: [api.tileUrl(key, ui.shade && singleBand)], tileSize: 256,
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

  // A map Chester drew as a choropleth comes back as one: its column, breaks and colours.
  async function choropleth(key: string, style: MapStyle | null | undefined, name: string) {
    if (!style) return null
    const c = await api.classes(key, style).catch(() => null)
    if (!c) return null
    const palette = colours(style.cmap, c.bins.length)
    legend = { title: `${name}: ${c.column} (${c.scheme})`, rows: legendRows(c, palette) }
    return stepExpression(c, palette)
  }

  async function draw(keys: string[]) {
    clear()
    note = ''
    singleBand = false
    legend = null
    const style = ui.selection?.kind === 'map' ? mapById(ui.selection.id)?.style : null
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
      const fill = await choropleth(key, style, d.name)
      if (keys !== currentKeys) return
      addLayer(`ds${i}`, key, fc, fill ?? colour)
      if (fc.truncated) note = `${d.name}: ${fc.features.length} von ${fc.total} Objekten gezeigt.`
    }
    // Leave room on the right for the legends, or they cover the data they explain.
    const right = legend || keys.length > 1 ? 230 : 50
    if (!bounds.isEmpty()) {
      map!.fitBounds(bounds, { padding: { top: 50, bottom: 50, left: 50, right }, maxZoom: 16,
                               duration: 700 })
    }
  }

  let currentKeys: string[] = []
  $effect(() => {
    const keys = shownKeys()
    void ui.shade // a toggle redraws the raster with or without its hillshade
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
  {#if note || singleBand}
    <div class="absolute left-3 top-12 flex items-center gap-3 rounded-md bg-panel/90 px-3 py-1.5 text-xs text-muted shadow">
      {#if note}<span>{note}</span>{/if}
      {#if singleBand}
        <label class="flex items-center gap-1.5 text-ink">
          <input type="checkbox" bind:checked={ui.shade} class="accent-[var(--color-accent)]" />Schummerung
        </label>
      {/if}
    </div>
  {/if}
  {#if probe}
    <div class="absolute bottom-11 left-3 rounded-md bg-panel/90 px-2.5 py-1 text-xs tabular-nums shadow">
      <span class="text-faint">{probe.name}:</span> <span class="font-medium text-ink">{probe.text}</span>
    </div>
  {/if}
  <div class="absolute bottom-8 right-3 flex flex-col items-end gap-2">
  {#if legend}
    <div class="rounded-md bg-panel/90 px-2.5 py-1.5 text-[0.7rem] leading-tight shadow">
      <div class="mb-1 font-medium text-ink">{legend.title}</div>
      {#each legend.rows as row (row.label)}
        <div class="flex items-center gap-1.5">
          <span class="h-2 w-3.5 rounded-sm" style="background:{row.colour}"></span>{row.label}
        </div>
      {/each}
    </div>
  {/if}
  {#if shownKeys().length > 1}
    <div class="rounded-md bg-panel/90 px-3 py-2 text-xs shadow">
      {#each shownKeys() as key, i (key)}
        <div class="flex items-center gap-2 py-0.5">
          <span class="h-2.5 w-2.5 rounded-sm" style="background:{PALETTE[i % PALETTE.length]}"></span>
          {datasetByKey(key)?.name ?? key}
        </div>
      {/each}
    </div>
  {/if}
  </div>
</div>
