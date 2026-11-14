<script lang="ts">
  import { api, type Table } from './api'
  import { datasetByKey, shownKeys, ui } from './state.svelte'

  const ROW = 30 // px — fixed, so the window of rendered rows is plain arithmetic
  let table = $state<Table | null>(null)
  let error = $state('')
  let scrollTop = $state(0)
  let height = $state(300)
  let body: HTMLDivElement | undefined = $state()

  const dataset = $derived(datasetByKey(ui.focus))
  const cols = $derived(table ? `3.5rem repeat(${table.columns.length}, minmax(8rem, 1fr))` : '')
  const width = $derived(table ? `${3.5 + 8 * table.columns.length}rem` : '100%')
  const first = $derived(Math.max(0, Math.floor(scrollTop / ROW) - 5))
  const window_ = $derived(table ? table.rows.slice(first, first + Math.ceil(height / ROW) + 10) : [])

  $effect(() => {
    const key = ui.focus
    table = null
    error = ''
    if (!key || datasetByKey(key)?.kind !== 'vector') return
    api.table(key).then((t) => { if (ui.focus === key) table = t }, (e) => (error = String(e)))
  })

  // A feature clicked on the map scrolls its row into view.
  $effect(() => {
    const f = ui.feature
    if (f === null || !body) return
    const top = f * ROW
    if (top < body.scrollTop || top > body.scrollTop + height - ROW) body.scrollTop = top - height / 2
  })

  function cell(v: unknown): string {
    if (v === null || v === undefined) return '—'
    if (typeof v === 'number') return Number.isInteger(v) ? String(v) : v.toFixed(3)
    return String(v)
  }
</script>

<section class="flex h-full flex-col border-t border-line bg-panel">
  <header class="flex items-center gap-2 border-b border-line px-3 py-1.5 text-xs text-muted">
    {#if shownKeys().length > 1}
      {#each shownKeys() as key (key)}
        <button class="tab" class:on={ui.focus === key} onclick={() => { ui.focus = key; ui.feature = null }}>
          {datasetByKey(key)?.name ?? key}
        </button>
      {/each}
    {:else if dataset}
      <span class="font-medium text-ink">{dataset.name}</span>
    {/if}
    {#if table}
      <span class="ml-auto tabular-nums">
        {table.rows.length < table.total ? `${table.rows.length} von ` : ''}{table.total} Zeilen
      </span>
    {/if}
  </header>

  {#if error}
    <p class="p-3 text-sm text-red-500">{error}</p>
  {:else if dataset?.kind === 'raster'}
    <p class="p-3 text-sm text-faint">Raster haben keine Attributtabelle.</p>
  {:else if table}
    <!-- Header and rows share one scroll box, so a wide table scrolls sideways as a whole. -->
    <div class="min-h-0 flex-1 overflow-auto" bind:this={body} bind:clientHeight={height}
         onscroll={(e) => (scrollTop = (e.currentTarget as HTMLDivElement).scrollTop)}>
      <div class="sticky top-0 z-10 grid border-b border-line bg-panel text-xs font-semibold text-muted"
           style="grid-template-columns: {cols}; width: max(100%, {width})">
        <div class="th">#</div>
        {#each table.columns as c (c)}<div class="th truncate" title={c}>{c}</div>{/each}
      </div>
      <div style="height:{table.rows.length * ROW}px; position:relative; width: max(100%, {width})">
        {#each window_ as row (row._id)}
          <button
            class="row grid w-full text-left text-xs"
            class:sel={ui.feature === row._id}
            style="top:{row._id * ROW}px; grid-template-columns: {cols}"
            onclick={() => (ui.feature = row._id)}
          >
            <div class="td text-faint">{row._id}</div>
            {#each table.columns as c (c)}<div class="td truncate" title={cell(row[c])}>{cell(row[c])}</div>{/each}
          </button>
        {/each}
      </div>
    </div>
  {:else if ui.focus}
    <p class="p-3 text-sm text-faint">Lädt…</p>
  {:else}
    <p class="p-3 text-sm text-faint">Links Daten oder eine Karte wählen.</p>
  {/if}
</section>

<style>
  .th, .td { padding: 0 0.6rem; line-height: 30px; }
  .row { position: absolute; left: 0; right: 0; height: 30px; border-bottom: 1px solid var(--color-line); }
  .row:hover { background: var(--color-hover); }
  .row.sel { background: var(--color-selected); }
  .tab { border-radius: 0.3rem; padding: 0.1rem 0.5rem; }
  .tab.on { background: var(--color-selected); color: var(--color-ink); }
</style>
