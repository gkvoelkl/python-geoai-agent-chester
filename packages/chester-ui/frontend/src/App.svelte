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
  import { columns, drag, fitWindow, reset } from './lib/columns.svelte'

  async function load() {
    try {
      ui.inventory = await api.inventory()
      ui.error = ''
    } catch (err) {
      ui.error = String(err)
    }
  }

  onMount(() => {
    load()
    fitWindow()
  })
  const VIEWS = [{ id: 'map', label: 'Karte' }, { id: '3d', label: '3D' },
                 { id: 'table', label: 'Tabelle' }, { id: 'graph', label: 'Zusammenhang' }] as const
  let settingsOpen = $state(false)

  const counts = $derived({
    data: ui.inventory?.datasets.length ?? 0,
    prompts: Object.keys(ui.inventory?.prompts ?? {}).length,
    maps: ui.inventory?.maps.length ?? 0,
  })
</script>

<!-- List left, the conversation in the middle, what it produced on the right (2026-11-15). -->
<svelte:window onresize={fitWindow} />
<!-- The two borders between the columns can be dragged (2026-11-15). -->
<div class="grid h-full overflow-hidden"
     style="grid-template-rows: auto minmax(0, 1fr);
            grid-template-columns: {columns.list}px {columns.chat}px minmax(0, 1fr)">
  <header class="col-span-3 flex items-center gap-4 border-b border-line bg-panel px-4 py-2">
    <img src="/chester.png" alt="" class="h-7 w-7 rounded-full ring-1 ring-line" />
    <span class="-ml-2 text-base font-semibold tracking-tight">Chester</span>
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

  <!-- Fixed grid places: the splitters below have them, and an auto-placed column would be
       pushed into the next free cell (the chat landed in the list's column). -->
  <div class="min-h-0 min-w-0" style="grid-row: 2; grid-column: 1"><Sidebar /></div>
  <div class="min-h-0 min-w-0" style="grid-row: 2; grid-column: 2"><Chat onTurnDone={load} /></div>

  {#each [['list', 2], ['chat', 3]] as const as [which, col] (which)}
    <!-- svelte-ignore a11y_no_static_element_interactions -->
    <div class="splitter" style="grid-row: 2; grid-column: {col}"
         title="Ziehen ändert die Breite · Doppelklick: zurücksetzen"
         onpointerdown={(e) => drag(which, e)} ondblclick={() => reset(which)}></div>
  {/each}

  <!-- Both bounds are needed: min-w-0 keeps <main> in its column, and the explicit
       minmax(0, 1fr) keeps its own single column from growing to the widest content. Without
       the second, a 40-column table made the map 3000 px wide behind a 750 px window, and
       fitBounds centred the data off screen (2026-11-14). -->
  <main class="grid min-h-0 min-w-0 overflow-hidden border-l border-line"
        style="grid-row: 2; grid-column: 3;
               grid-template-rows: auto auto minmax(0, 1fr); grid-template-columns: minmax(0, 1fr)">
    <div><Details /></div>
    <nav class="flex gap-1 border-b border-line bg-panel px-3 py-1.5 text-xs" aria-label="Ansicht">
      {#each VIEWS as v (v.id)}
        <button class="view" class:on={ui.view === v.id} onclick={() => (ui.view = v.id)}>{v.label}</button>
      {/each}
    </nav>
    <div class="relative min-h-0">
      <!-- The map stays mounted under the other views: switching back keeps its view and layers. -->
      <div class="h-full" class:invisible={ui.view !== 'map' && ui.view !== '3d'}><MapView /></div>
      <!-- z-[5]: above the map's own controls and attribution (z-index 2) -->
      {#if ui.view === 'table'}<div class="absolute inset-0 z-[5] bg-panel"><TableView /></div>{/if}
      {#if ui.view === 'graph'}<div class="absolute inset-0 z-[5] bg-canvas"><GraphView /></div>{/if}
    </div>
  </main>
</div>
{#if settingsOpen}<Settings onClose={() => (settingsOpen = false)} />{/if}

<style>
  /* A 9 px grab zone straddling the column border, drawn as a line on hover. */
  .splitter { justify-self: start; z-index: 30; width: 9px; margin-left: -5px; cursor: col-resize;
              position: relative; }
  .splitter::after { content: ''; position: absolute; inset: 0 4px; background: transparent;
                     transition: background 0.15s; }
  .splitter:hover::after, .splitter:active::after { background: var(--color-accent); }
  .view { border-radius: 0.3rem; padding: 0.2rem 0.6rem; color: var(--color-muted); }
  .view.on { background: var(--color-selected); color: var(--color-ink); }
</style>
