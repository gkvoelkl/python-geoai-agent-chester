<script lang="ts">
  import { downloadUrl } from './api'
  import { datasetByKey, mapById, shownKeys, ui } from './state.svelte'

  const dataset = $derived(ui.selection?.kind === 'dataset' ? datasetByKey(ui.selection.key) : undefined)
  const mapEntry = $derived(ui.selection?.kind === 'map' ? mapById(ui.selection.id) : undefined)
  const promptId = $derived(ui.selection?.kind === 'prompt' ? ui.selection.id : null)
  const promptIds = $derived(promptId ? [promptId] : dataset?.prompts ?? (mapEntry ? [mapEntry.prompt] : []))

  function size(bytes: number): string {
    return bytes > 1e6 ? `${(bytes / 1e6).toFixed(1)} MB` : `${Math.max(1, Math.round(bytes / 1e3))} kB`
  }

  function when(ts: string): string {
    return new Date(ts).toLocaleString('de-DE', { dateStyle: 'medium', timeStyle: 'short',
                                                  timeZone: 'Europe/Berlin' })
  }
</script>

{#if promptId}
  <div class="flex items-center gap-3 border-b border-line bg-panel px-4 py-2 text-xs text-muted">
    <span class="chip prompt">Prompt</span><span>{shownKeys().length} Daten</span>
  </div>
{/if}
{#if dataset || mapEntry}
  <div class="flex flex-wrap items-center gap-x-4 gap-y-1 border-b border-line bg-panel px-4 py-2 text-xs text-muted">
    <span class="text-sm font-semibold text-ink">{dataset?.name ?? mapEntry?.name}</span>
    {#if dataset}
      {#if dataset.role}<span class="chip {dataset.role}">{dataset.role === 'input' ? 'Input' : 'Output'}</span>{/if}
      <span>{dataset.source}</span>
      {#if dataset.crs}<span title={dataset.crs_warning ?? ''}>{dataset.crs}{dataset.crs_warning ? ' ⚠' : ''}</span>{/if}
      <span>{size(dataset.size_bytes)}</span>
      {#if dataset.licence}<span>{dataset.licence}</span>{/if}
      <span>läuft ab {dataset.expires}</span>
      <a class="text-accent hover:underline" href={downloadUrl(dataset.dataset)} download>Herunterladen</a>
    {:else if mapEntry}
      <span class="chip map">Karte</span><span>{mapEntry.datasets.length} Layer</span>
      {#if mapEntry.layers_inferred}
        <span title="Chester-Team: der Orchestrator sieht die Karte, nicht welche Layer ein Ressort hineinzeichnete — gezeigt werden die Daten des Laufs">Layer erschlossen</span>
      {/if}
    {/if}
  </div>
{/if}
{#if dataset || mapEntry || promptId}
  {#each promptIds as id (id)}
    {@const p = ui.inventory?.prompts[id]}
    {#if p}
      <div class="flex items-baseline gap-3 border-b border-line bg-panel px-4 py-1.5 text-xs">
        <span class="text-faint">{when(p.ts)}</span>
        <span class="text-ink">„{p.text}"</span>
        <span class="ml-auto text-faint">{p.agent} · {p.model}</span>
      </div>
    {/if}
  {/each}
{/if}

<style>
  .chip { border-radius: 9999px; padding: 0.05rem 0.5rem; font-weight: 600; }
  .chip.input { background: rgb(14 165 233 / 0.15); color: rgb(14 165 233); }
  .chip.output { background: rgb(20 184 166 / 0.15); color: var(--color-accent); }
  .chip.prompt { background: rgb(234 179 8 / 0.15); color: rgb(202 138 4); }
  .chip.map { background: rgb(139 92 246 / 0.15); color: rgb(139 92 246); }
</style>
