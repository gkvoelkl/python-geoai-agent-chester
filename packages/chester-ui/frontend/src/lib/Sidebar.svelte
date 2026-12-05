<script lang="ts">
  import type { Dataset } from './api'
  import { downloadUrl } from './api'
  import { promptKeys, promptsNewestFirst, selectDataset, selectMap, selectPrompt, ui } from './state.svelte'

  const groups = [
    { role: 'input', title: 'Input', hint: 'aus Connectoren' },
    { role: 'output', title: 'Output', hint: 'von Prompts berechnet' },
    { role: null, title: 'Ohne Prompt', hint: 'eigene Daten, ältere Läufe' },
  ] as const

  const visible = $derived.by(() => {
    const f = ui.filter.trim().toLowerCase()
    const all = ui.inventory?.datasets ?? []
    return f ? all.filter((d) => `${d.name} ${d.source} ${d.crs}`.toLowerCase().includes(f)) : all
  })

  function count(d: Dataset): string {
    if (d.kind === 'raster') return d.size ? `${d.size[0]}×${d.size[1]} px` : 'Raster'
    return `${d.features ?? '?'} ${d.geometry_type ?? ''}`.trim()
  }

  function when(ts: string): string {
    return new Date(ts).toLocaleString('de-DE', { dateStyle: 'short', timeStyle: 'short',
                                                  timeZone: 'Europe/Berlin' })
  }

  function isSelected(key: string) {
    return ui.selection?.kind === 'dataset' && ui.selection.key === key
  }
</script>

<aside class="flex h-full min-h-0 flex-col border-r border-line bg-panel">
  <div class="flex gap-1 px-3 pt-3 text-xs">
    <button class="tab" class:on={ui.tab === 'data'} onclick={() => (ui.tab = 'data')}>Daten</button>
    <button class="tab" class:on={ui.tab === 'prompts'} onclick={() => (ui.tab = 'prompts')}>
      Prompts <span class="text-faint">{Object.keys(ui.inventory?.prompts ?? {}).length}</span>
    </button>
  </div>

  {#if ui.tab === 'prompts'}
  <div class="flex-1 overflow-y-auto px-2 py-2">
    {#each promptsNewestFirst() as p (p.id)}
      <button class="prompt" class:active={ui.selection?.kind === 'prompt' && ui.selection.id === p.id}
              onclick={() => selectPrompt(p.id)}>
        <span class="line-clamp-2 text-sm">{p.text}</span>
        <span class="mt-0.5 flex gap-2 text-[0.7rem] text-faint">
          <span>{when(p.ts)}</span><span>{p.agent}</span><span class="ml-auto">{promptKeys(p.id).length} Daten</span>
        </span>
      </button>
    {:else}
      <p class="px-2 pt-6 text-sm text-faint">Noch keine Prompts im Cache.</p>
    {/each}
  </div>
  {:else}
  <div class="p-3">
    <input
      class="w-full rounded-md border border-line bg-canvas px-3 py-1.5 text-sm outline-none
             placeholder:text-faint focus:border-accent"
      placeholder="Daten filtern…"
      bind:value={ui.filter}
    />
  </div>

  <div class="flex-1 overflow-y-auto px-2 pb-4">
    {#if ui.inventory && ui.inventory.maps.length}
      <h2 class="section">Karten <span class="hint">mehrere Daten</span></h2>
      {#each ui.inventory.maps as m (m.id)}
        <button
          class="item"
          class:active={ui.selection?.kind === 'map' && ui.selection.id === m.id}
          onclick={() => selectMap(m.id)}
        >
          <span class="dot bg-violet-500"></span>
          <span class="truncate">{m.name}</span>
          <span class="meta">{m.datasets.length} Layer</span>
        </button>
      {/each}
    {/if}

    {#each groups as g (g.title)}
      {@const items = visible.filter((d) => d.role === g.role)}
      {#if items.length}
        <h2 class="section">{g.title} <span class="hint">{g.hint}</span></h2>
        {#each items as d (d.dataset)}
          <div class="dsrow">
            <button class="item" class:active={isSelected(d.dataset)} onclick={() => selectDataset(d.dataset)}>
              <span class="dot {d.role === 'input' ? 'bg-sky-500' : d.role === 'output' ? 'bg-accent' : 'bg-faint'}"></span>
              <span class="truncate">{d.name}</span>
              <span class="meta">{count(d)}</span>
            </button>
            <a class="download" href={downloadUrl(d.dataset)} download title="Herunterladen"
               aria-label="{d.name} herunterladen">⤓</a>
          </div>
        {/each}
      {/if}
    {/each}

    {#if ui.inventory && !ui.inventory.datasets.length}
      <p class="px-2 pt-6 text-sm text-faint">Der Cache ist leer.</p>
    {/if}
  </div>
  {/if}
</aside>

<style>
  /* Download beside each dataset (2026-12-05): shown on hover, so the list stays calm. */
  .dsrow { position: relative; }
  .download { position: absolute; right: 0.25rem; top: 50%; transform: translateY(-50%);
              display: none; padding: 0.1rem 0.45rem; border-radius: 0.375rem;
              background: var(--color-panel); color: var(--color-muted); font-size: 1rem; }
  .dsrow:hover .download, .download:focus-visible { display: block; }
  .download:hover { color: var(--color-ink); background: var(--color-hover); }
  .tab { border-radius: 0.375rem; padding: 0.2rem 0.6rem; color: var(--color-muted); }
  .tab.on { background: var(--color-selected); color: var(--color-ink); }
  .prompt { display: flex; width: 100%; flex-direction: column; border-radius: 0.375rem;
            padding: 0.45rem 0.55rem; text-align: left; }
  .prompt:hover { background: var(--color-hover); }
  .prompt.active { background: var(--color-selected); }
  .section {
    margin: 1rem 0.5rem 0.35rem;
    font-size: 0.7rem;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: var(--color-muted);
  }
  .hint {
    margin-left: 0.35rem;
    font-weight: 400;
    letter-spacing: 0;
    text-transform: none;
    color: var(--color-faint);
  }
  .item {
    display: flex;
    width: 100%;
    align-items: center;
    gap: 0.55rem;
    border-radius: 0.375rem;
    padding: 0.35rem 0.5rem;
    text-align: left;
    font-size: 0.875rem;
  }
  .item:hover {
    background: var(--color-hover);
  }
  .item.active {
    background: var(--color-selected);
    color: var(--color-ink);
  }
  .dot {
    width: 0.5rem;
    height: 0.5rem;
    flex: none;
    border-radius: 9999px;
  }
  .meta {
    margin-left: auto;
    flex: none;
    font-size: 0.75rem;
    color: var(--color-faint);
    font-variant-numeric: tabular-nums;
  }
</style>
