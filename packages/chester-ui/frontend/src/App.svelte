<script lang="ts">
  import { onMount } from 'svelte'
  import { api } from './lib/api'
  import Chat from './lib/Chat.svelte'
  import Details from './lib/Details.svelte'
  import GraphView from './lib/GraphView.svelte'
  import MapView from './lib/MapView.svelte'
  import Settings from './lib/Settings.svelte'
  import { chosen, choose, type Theme } from './lib/theme'
  import Sidebar from './lib/Sidebar.svelte'
  import TableView from './lib/TableView.svelte'
  import { ui } from './lib/state.svelte'

  async function load() {
    try {
      ui.inventory = await api.inventory()
      ui.error = ''
    } catch (err) {
      ui.error = String(err)
    }
  }

  onMount(load)
  let settingsOpen = $state(false)

  const counts = $derived({
    data: ui.inventory?.datasets.length ?? 0,
    prompts: Object.keys(ui.inventory?.prompts ?? {}).length,
    maps: ui.inventory?.maps.length ?? 0,
  })
</script>

<div class="grid h-full overflow-hidden"
     style="grid-template-rows: auto minmax(0, 1fr); grid-template-columns: 19rem minmax(0, 1fr) 24rem">
  <header class="col-span-3 flex items-center gap-4 border-b border-line bg-panel px-4 py-2">
    <span class="text-base font-semibold tracking-tight">Chester</span>
    <span class="text-xs text-faint">
      {counts.data} Daten · {counts.prompts} Prompts · {counts.maps} Karten
    </span>
    {#if ui.error}<span class="text-xs text-red-500">{ui.error}</span>{/if}
    <button class="ml-auto rounded-md border border-line px-2.5 py-1 text-xs hover:bg-hover" onclick={load}>
      Neu laden
    </button>
    <select class="rounded-md border border-line bg-panel px-1.5 py-1 text-xs" title="Darstellung"
            value={chosen()} onchange={(e) => choose((e.currentTarget as HTMLSelectElement).value as Theme)}>
      <option value="system">System</option><option value="light">Hell</option><option value="dark">Dunkel</option>
    </select>
    <button class="rounded-md border border-line px-2.5 py-1 text-xs hover:bg-hover"
            onclick={() => (settingsOpen = true)}>Einstellungen</button>
  </header>

  <Sidebar />

  <!-- Both bounds are needed: min-w-0 keeps <main> in its column, and the explicit
       minmax(0, 1fr) keeps its own single column from growing to the widest content. Without
       the second, a 40-column table made the map 3000 px wide behind a 750 px window, and
       fitBounds centred the data off screen (2026-11-14). -->
  <main class="grid min-h-0 min-w-0 overflow-hidden"
        style="grid-template-rows: auto 3fr 2fr; grid-template-columns: minmax(0, 1fr)">
    <div><Details /></div>
    <div class="relative min-h-0">
      <!-- The map stays mounted under the graph: switching back keeps its view and layers. -->
      <div class="h-full" class:invisible={ui.view !== 'map'}><MapView /></div>
      <!-- z-[5]: above the map's own controls and attribution (z-index 2), below the toggle -->
      {#if ui.view === 'graph'}<div class="absolute inset-0 z-[5] bg-canvas"><GraphView /></div>{/if}
      <div class="absolute left-3 top-3 z-10 flex rounded-md bg-panel/95 p-0.5 text-xs shadow">
        <button class="view" class:on={ui.view === 'map'} onclick={() => (ui.view = 'map')}>Karte</button>
        <button class="view" class:on={ui.view === 'graph'} onclick={() => (ui.view = 'graph')}>Zusammenhang</button>
      </div>
    </div>
    <div class="min-h-0"><TableView /></div>
  </main>

  <Chat onTurnDone={load} />
</div>
{#if settingsOpen}<Settings onClose={() => (settingsOpen = false)} />{/if}

<style>
  .view { border-radius: 0.3rem; padding: 0.2rem 0.6rem; color: var(--color-muted); }
  .view.on { background: var(--color-selected); color: var(--color-ink); }
</style>
