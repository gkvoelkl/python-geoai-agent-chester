<script lang="ts">
  // Beside the graph: the `run_code` programs Chester-Code ran for the selected prompt — the
  // computation behind the data, readable and copyable (Phase UI.4, a first step of RS).
  // Highlighting is done by highlight.js (Python only, so the bundle stays small); its output
  // escapes the source, the program is never inserted as HTML itself.
  import hljs from 'highlight.js/lib/core'
  import python from 'highlight.js/lib/languages/python'
  import { datasetByKey, mapById, ui } from './state.svelte'

  hljs.registerLanguage('python', python)

  const promptId = $derived.by(() => {
    const s = ui.selection
    if (!s) return null
    if (s.kind === 'prompt') return s.id
    if (s.kind === 'map') return mapById(s.id)?.prompt ?? null
    return datasetByKey(s.key)?.prompts[0] ?? null
  })
  const programs = $derived(promptId ? ui.inventory?.prompts[promptId]?.programs ?? [] : [])
  let index = $state(0)
  let copied = $state(false)
  $effect(() => { void promptId; index = 0 })
  const code = $derived(programs[Math.min(index, programs.length - 1)] ?? '')
  const html = $derived(code ? hljs.highlight(code, { language: 'python' }).value : '')

  async function copy() {
    await navigator.clipboard.writeText(code)
    copied = true
    setTimeout(() => (copied = false), 1200)
  }
</script>

{#if programs.length}
  <!-- Beside the graph, not over it: an overlay hid the end of the chain it explains. -->
  <aside class="flex w-[44%] min-w-72 shrink-0 flex-col overflow-hidden border-l border-line bg-panel">
    <header class="flex items-center gap-1 border-b border-line px-3 py-1.5 text-xs text-muted">
      <span class="mr-2 font-medium text-ink">Programm</span>
      {#each programs as _, i (i)}
        <button class="tab" class:on={i === index} onclick={() => (index = i)}>{i + 1}</button>
      {/each}
      <span class="ml-2 text-faint">Chester-Code · run_code</span>
      <button class="ml-auto rounded border border-line px-2 py-0.5 hover:bg-hover" onclick={copy}>
        {copied ? 'kopiert' : 'Kopieren'}
      </button>
    </header>
    <pre class="flex-1 overflow-auto p-3 text-[0.72rem] leading-snug"><code class="hljs">{@html html}</code></pre>
  </aside>
{/if}

<style>
  .tab { border-radius: 0.3rem; padding: 0 0.45rem; }
  .tab.on { background: var(--color-selected); color: var(--color-ink); }
  pre :global(.hljs-keyword), pre :global(.hljs-built_in) { color: #8b5cf6; }
  pre :global(.hljs-string) { color: #0d9488; }
  pre :global(.hljs-number), pre :global(.hljs-literal) { color: #ca8a04; }
  pre :global(.hljs-comment) { color: var(--color-faint); font-style: italic; }
  pre :global(.hljs-title), pre :global(.hljs-function) { color: #0ea5e9; }
</style>
