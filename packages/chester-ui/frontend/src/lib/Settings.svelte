<script lang="ts">
  // Chester's config as text, checked by the server before it is written (`chester/ui/
  // settings.py`): valid JSON, a model, no edit lost to a change made elsewhere meanwhile.
  let { onClose }: { onClose: () => void } = $props()

  let text = $state('')
  let path = $state('')
  let mtime = $state(0)
  let error = $state('')
  let saved = $state('')
  let busy = $state(false)

  async function load() {
    const res = await fetch('/api/settings')
    const body = await res.json()
    text = body.text
    path = body.path
    mtime = body.mtime
  }
  load()

  async function save() {
    busy = true
    error = ''
    saved = ''
    const res = await fetch('/api/settings', { method: 'PUT', headers: { 'Content-Type': 'application/json' },
                                               body: JSON.stringify({ text, mtime }) })
    const body = await res.json()
    busy = false
    if (!res.ok) { error = body.detail ?? res.statusText; return }
    mtime = body.mtime
    saved = `Gespeichert, die vorige Fassung liegt in ${body.backup.split('/').pop()}.`
  }

  function onKey(e: KeyboardEvent) {
    if (e.key === 'Escape') onClose()
    if (e.key === 's' && (e.metaKey || e.ctrlKey)) { e.preventDefault(); save() }
  }
</script>

<!-- svelte-ignore a11y_no_static_element_interactions -->
<div class="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-6" onkeydown={onKey}>
  <div class="flex h-full max-h-[48rem] w-full max-w-3xl flex-col rounded-lg border border-line bg-panel shadow-xl">
    <header class="flex items-baseline gap-3 border-b border-line px-4 py-2.5">
      <h2 class="text-sm font-semibold">Einstellungen</h2>
      <span class="truncate text-xs text-faint">{path}</span>
      <button class="ml-auto text-xs text-muted hover:text-ink" onclick={onClose}>Schließen</button>
    </header>
    <textarea class="flex-1 resize-none bg-canvas p-3 font-mono text-xs leading-relaxed outline-none"
              spellcheck="false" bind:value={text}></textarea>
    <footer class="flex items-center gap-3 border-t border-line px-4 py-2.5 text-xs">
      {#if error}<span class="text-red-500">{error}</span>
      {:else if saved}<span class="text-accent">{saved}</span>
      {:else}<span class="text-faint">Wirkt beim nächsten Start des Gateways (./start.sh).</span>{/if}
      <button class="ml-auto rounded-md border border-line px-3 py-1 hover:bg-hover" onclick={load}>Neu laden</button>
      <button class="rounded-md bg-accent px-3 py-1 font-medium text-white disabled:opacity-50"
              onclick={save} disabled={busy}>Speichern</button>
    </footer>
  </div>
</div>
