// The LoD2 shells in the 3D tab (2026-11-15): a CityJSON from the cache, drawn by three.js
// as a MapLibre custom layer on the basemap — roofs, walls, the real building, not a box
// raised from its footprint. The server sends one triangle soup in web-mercator metres
// around a centre (chester/ui/city3d.py); here it only gets placed. three.js is loaded on
// the first 3D view, so the flat map does not pay for it.

import type { CustomLayerInterface, Map as MapLibre } from 'maplibre-gl'

export interface CityModel { name: string; bbox: [number, number, number, number]; licence: string; buildings: number }
interface CityMesh { name: string; centre: [number, number]; positions: number[]; colours: number[];
                     buildings: number; parts: [string, number, number][] }

const CIRCUMFERENCE = 2 * Math.PI * 6378137 // web-mercator metres per mercator unit
const meshes = new Map<string, Promise<CityMesh>>()

function load(name: string): Promise<CityMesh> {
  if (!meshes.has(name)) {
    meshes.set(name, fetch(`/api/city/${encodeURIComponent(name)}`).then(async (r) => {
      if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail ?? r.statusText)
      return r.json()
    }))
  }
  return meshes.get(name)!
}

export async function models(): Promise<CityModel[]> {
  const r = await fetch('/api/city')
  return r.ok ? r.json() : []
}

/** The vertices of the buildings ``only`` names (all with null): positions and colours. */
function pick(mesh: CityMesh, only: Set<string> | null) {
  if (!only) return { positions: mesh.positions, colours: mesh.colours, count: mesh.parts.length }
  const positions: number[] = [], colours: number[] = []
  let count = 0
  for (const [gml, start, n] of mesh.parts) {
    if (!only.has(gml)) continue
    count += 1
    positions.push(...mesh.positions.slice(start * 3, (start + n) * 3))
    colours.push(...mesh.colours.slice(start * 3, (start + n) * 3))
  }
  return { positions, colours, count }
}

async function layer(id: string, mesh: CityMesh, only: Set<string> | null): Promise<CustomLayerInterface> {
  const THREE = await import('three')
  const camera = new THREE.Camera()
  const scene = new THREE.Scene()
  let renderer: InstanceType<typeof THREE.WebGLRenderer>
  const geometry = new THREE.BufferGeometry()
  const { positions, colours } = pick(mesh, only)
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3))
  geometry.setAttribute('color', new THREE.Uint8BufferAttribute(colours, 3, true))
  geometry.computeVertexNormals() // a triangle soup: flat faces, sharp roof edges
  scene.add(new THREE.Mesh(geometry, new THREE.MeshLambertMaterial({ vertexColors: true,
                                                                      side: THREE.DoubleSide })))
  scene.add(new THREE.AmbientLight(0xffffff, 1.6))
  const sun = new THREE.DirectionalLight(0xffffff, 1.8)
  sun.position.set(-1, 1, 2) // from the north-west, like the hillshade
  scene.add(sun)
  // Mercator units: x east, y south. The mesh is metres with y north, z up.
  const k = 1 / CIRCUMFERENCE
  const place = new THREE.Matrix4()
    .makeTranslation(0.5 + mesh.centre[0] * k, 0.5 - mesh.centre[1] * k, 0)
    .scale(new THREE.Vector3(k, -k, k))
  return {
    id, type: 'custom', renderingMode: '3d',
    onAdd(map: MapLibre, gl: WebGL2RenderingContext) {
      renderer = new THREE.WebGLRenderer({ canvas: map.getCanvas(), context: gl, antialias: true })
      renderer.autoClear = false
    },
    onRemove() { geometry.dispose() },
    render(_gl, options) {
      camera.projectionMatrix = new THREE.Matrix4()
        .fromArray(options.defaultProjectionData.mainMatrix as unknown as number[]).multiply(place)
      renderer.resetState()
      renderer.render(scene, camera)
    },
  }
}

const shown = new Set<string>()

/** Remove every shell layer. */
export function hideCity(map: MapLibre) {
  for (const id of shown) if (map.getLayer(id)) map.removeLayer(id)
  shown.clear()
}

const overlaps = (a: number[], b: number[]) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3]

/** Draw the models that overlap ``bounds`` [w, s, e, n]; the GML ids drawn and a note.
 *  ``only``: the GML ids of the selected footprints — just those buildings; null: all. */
export async function showCity(map: MapLibre, bounds: number[],
                               only: Set<string> | null): Promise<{ ids: Set<string>; note: string }> {
  hideCity(map)
  const ids = new Set<string>()
  const notes: string[] = []
  for (const model of (await models()).filter((m) => overlaps(m.bbox, bounds))) {
    try {
      const mesh = await load(model.name)
      const { count } = pick(mesh, only)
      if (!count) continue
      const id = `city-${model.name}`
      if (map.getLayer(id)) map.removeLayer(id)
      map.addLayer(await layer(id, mesh, only))
      shown.add(id)
      for (const [gml] of mesh.parts) if (!only || only.has(gml)) ids.add(gml)
      notes.push(`${count} LoD2-Gebäude aus ${model.name}`)
    } catch (e) {
      notes.push(`${model.name}: ${(e as Error).message}`)
    }
  }
  return { ids, note: notes.join(' · ') }
}
