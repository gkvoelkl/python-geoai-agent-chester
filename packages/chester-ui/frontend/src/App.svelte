<script lang="ts">
  import { onMount } from 'svelte'
  import { api } from './lib/api'
  import Chat from './lib/Chat.svelte'
  import Details from './lib/Details.svelte'
  import MapView from './lib/MapView.svelte'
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
  </header>

  <Sidebar />

  <main class="grid min-h-0" style="grid-template-rows: auto 3fr 2fr">
    <div><Details /></div>
    <div class="min-h-0"><MapView /></div>
    <div class="min-h-0"><TableView /></div>
  </main>

  <Chat onTurnDone={load} />
</div>
