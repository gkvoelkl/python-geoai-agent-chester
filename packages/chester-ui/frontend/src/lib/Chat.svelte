<script lang="ts">
  import { onMount } from 'svelte'
  import { markdown } from './markdown'
  import { promptsNewestFirst, selectLastOutputs, selectMap, selectPrompt, ui } from './state.svelte'

  interface Agent { kind: string; label: string; port: number; up: boolean }
  import TurnDetails, { type Step } from './TurnDetails.svelte'
  interface PlanItem { content?: string; active_form?: string; status?: string }
  interface Turn { prompt: string; answer: string; steps: Step[]; error: string; busy: boolean;
                   started: string; plan: PlanItem[]; agent: string; thinking: string;
                   metrics: Record<string, unknown> | null; note?: string; recorded?: string }
  // Same markers as the dashboard's plan panel (planpanel.py), so both read alike.
  const MARK: Record<string, string> = { pending: '○', in_progress: '▶', completed: '✓',
                                         cancelled: '✗', blocked: '⏸' }

  function planOf(args: unknown): PlanItem[] | null {
    try {
      const parsed = typeof args === 'string' ? JSON.parse(args) : args
      return Array.isArray(parsed?.items) ? parsed.items : null
    } catch { return null }
  }

  let { onTurnDone }: { onTurnDone: () => Promise<void> } = $props()

  let agents = $state<Agent[]>([])
  let agent = $state('agent')
  let text = $state('')
  let turns = $state<Turn[]>([])
  let log: HTMLDivElement | undefined = $state()
  const busy = $derived(turns.some((t) => t.busy))
  // The conversation so far comes from the cache (prompt + answer in the relations), so it
  // survives a reload — and leaves with the cache, like the data it produced.
  const history = $derived(promptsNewestFirst().slice().reverse())

  function when(ts: string): string {
    return new Date(ts).toLocaleString('de-DE', { dateStyle: 'short', timeStyle: 'short',
                                                  timeZone: 'Europe/Berlin' })
  }

  async function loadAgents() {
    agents = await (await fetch('/api/agents')).json()
    const up = agents.find((a) => a.up)
    if (up && !agents.find((a) => a.kind === agent)?.up) agent = up.kind
  }
  onMount(loadAgents)

  function scrollDown() {
    queueMicrotask(() => log && (log.scrollTop = log.scrollHeight))
  }
  $effect(() => { if (history.length) scrollDown() })

  function apply(turn: Turn, event: Record<string, unknown>) {
    if (event.type === 'chunk') turn.answer += String(event.text ?? '')
    else if (event.type === 'tool') {
      // The plan is state, not one more event: the newest write_plan replaces the box.
      const plan = event.name === 'write_plan' ? planOf(event.args) : null
      if (plan) turn.plan = plan
      else turn.steps.push({ name: String(event.name), ok: null,
                             args: event.args == null ? undefined : String(event.args) })
    }
    else if (event.type === 'tool_result') {
      const step = [...turn.steps].reverse().find((s) => s.name === event.name && s.ok === null)
      if (step) {
        step.ok = !event.error
        step.result = event.result == null ? undefined : String(event.result)
        step.seconds = typeof event.duration === 'number' ? event.duration : undefined
      }
    } else if (event.type === 'thinking') turn.thinking += String(event.text ?? '')
    else if (event.type === 'metrics') turn.metrics = event
    else if (event.type === 'error') turn.error = String(event.message)
  }

  // After a turn the cache holds what it produced; show the newest map, else its last output.
  function selectNewest() {
    const inv = ui.inventory
    if (!inv) return
    const newest = Object.values(inv.prompts).sort((a, b) => b.ts.localeCompare(a.ts))[0]
    if (!newest) return
    const map = inv.maps.find((m) => m.prompt === newest.id)
    if (map) return selectMap(map.id)
    selectLastOutputs(newest.id)
  }

  // `/verbose` is the UI's own switch: the gateway session is always verbose (the plan needs
  // it), so forwarding `/verbose off` would only cost the plan. Shown: arguments, results,
  // thinking, cost — kept per viewer. On by default since 2026-11-17: the details are what
  // a GIS-competent reader checks first; only an explicit `/verbose off` hides them.
  // A bare `/verbose` only reports, as in SelmaKit. It used to toggle — and since the
  // details start on, it switched them off and the browser kept that (2026-12-05). The new
  // key drops such a stuck 'off'.
  const KEY = 'chester-details-v2'
  let details = $state((() => { try { return localStorage.getItem(KEY) !== 'off' } catch { return true } })())
  function verbose(arg: string) {
    if (arg === 'on' || arg === 'off') details = arg === 'on'
    try { localStorage.setItem(KEY, details ? 'on' : 'off') } catch { /* not kept */ }
    turns.push({ prompt: `/verbose ${arg}`.trim(), answer: '', steps: [], error: '', busy: false,
                 started: new Date().toISOString(), plan: [], agent, thinking: '', metrics: null,
                 note: (details ? 'Details an: Werkzeuge mit Argumenten und Ergebnis, Denken, Kosten.'
                                : 'Details aus.') + (arg ? '' : ' Schalten mit /verbose on oder /verbose off.') })
    scrollDown()
  }

  async function send() {
    const prompt = text.trim()
    if (!prompt || busy) return
    const command = prompt.match(/^\/verbose(?:\s+(on|off))?\s*$/i)
    if (command) { text = ''; verbose((command[1] ?? '').toLowerCase()); return }
    text = ''
    turns.push({ prompt, answer: '', steps: [], error: '', busy: true, started: new Date().toISOString(),
                 plan: [], agent, thinking: '', metrics: null })
    const turn = turns[turns.length - 1]
    scrollDown()
    try {
      const res = await fetch('/api/chat', { method: 'POST', headers: { 'Content-Type': 'application/json' },
                                             body: JSON.stringify({ agent, text: prompt }) })
      const reader = res.body!.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      for (;;) {
        const { value, done } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        let cut: number
        while ((cut = buffer.indexOf('\n\n')) >= 0) {
          const block = buffer.slice(0, cut)
          buffer = buffer.slice(cut + 2)
          for (const line of block.split('\n')) {
            if (line.startsWith('data: ')) apply(turn, JSON.parse(line.slice(6)))
          }
          scrollDown()
        }
      }
    } catch (err) {
      turn.error = String(err)
    }
    turn.busy = false
    await onTurnDone()
    // Recorded in the cache now? Then this live entry stands for it — it carries what the
    // history cannot (tool arguments, results, thinking, cost), so the history copy is hidden.
    turn.recorded = history.find((p) => p.text === turn.prompt && p.ts >= turn.started.slice(0, 19))?.id
    selectNewest()
    loadAgents()
  }

  // A run takes minutes: the clock and the current step show it is alive, not hung.
  let now = $state(Date.now())
  $effect(() => {
    if (!busy) return
    const timer = setInterval(() => (now = Date.now()), 1000)
    return () => clearInterval(timer)
  })
  function elapsed(t: Turn): string {
    const s = Math.max(0, Math.round((now - Date.parse(t.started)) / 1000))
    return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
  }

  let stopping = $state(false)
  // The cancel goes to the agent that runs the turn, not to whatever is selected now —
  // switching mid-run once sent it to the wrong gateway and the run went on (2026-11-15).
  async function stop(turn: Turn) {
    stopping = true
    await fetch('/api/cancel', { method: 'POST', headers: { 'Content-Type': 'application/json' },
                                 body: JSON.stringify({ agent: turn.agent }) })
  }
  $effect(() => { if (!busy) stopping = false })

  // ↑/↓ walk through earlier prompts, as in a shell: the cached history plus this session's
  // turns, oldest first, without repeats in a row. ↑ only on the first line and ↓ only on the
  // last, so a multi-line prompt can still be edited; the unsent draft comes back at the end.
  const recall = $derived.by(() => {
    const all = [...history.map((p) => p.text), ...turns.map((t) => t.prompt)]
    return all.filter((p, i) => p && p !== all[i - 1])
  })
  let recallAt = $state(-1) // -1: not browsing; else index into `recall`
  let draft = ''

  function browse(e: KeyboardEvent, step: -1 | 1): boolean {
    const box = e.currentTarget as HTMLTextAreaElement
    const before = box.value.slice(0, box.selectionStart)
    const after = box.value.slice(box.selectionEnd)
    if (step < 0 ? before.includes('\n') : after.includes('\n')) return false
    if (!recall.length) return false
    if (recallAt < 0) {
      if (step > 0) return false
      draft = text
      recallAt = recall.length
    }
    const next = recallAt + step
    if (next < 0) return true // already at the oldest
    if (next >= recall.length) { recallAt = -1; text = draft; return true }
    recallAt = next
    text = recall[next]
    queueMicrotask(() => box.setSelectionRange(text.length, text.length))
    return true
  }

  function onKey(e: KeyboardEvent) {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); recallAt = -1; send(); return }
    if ((e.key === 'ArrowUp' || e.key === 'ArrowDown') && !e.shiftKey && !e.altKey && !e.metaKey) {
      if (browse(e, e.key === 'ArrowUp' ? -1 : 1)) e.preventDefault()
      return
    }
    if (e.key.length === 1 || e.key === 'Backspace' || e.key === 'Delete') recallAt = -1
  }
</script>

<aside class="chat flex h-full min-h-0 flex-col bg-panel">
  <div class="flex gap-1 border-b border-line p-2">
    {#each agents as a (a.kind)}
      <button class="agent" class:on={agent === a.kind} onclick={() => (agent = a.kind)} disabled={busy}
              title={busy ? 'Während eines Laufs fest — erst abwarten oder abbrechen'
                     : a.up ? `läuft auf :${a.port}` : `nicht gestartet (:${a.port})`}>
        <span class="h-1.5 w-1.5 rounded-full {a.up ? 'bg-emerald-500' : 'bg-faint'}"></span>{a.label}
      </button>
    {/each}
  </div>

  <div class="flex-1 space-y-4 overflow-y-auto overflow-x-hidden p-3 text-sm" bind:this={log}>
    {#each history.filter((p) => !turns.some((t) => t.recorded === p.id)) as p (p.id)}
      <button class="ml-6 block w-[calc(100%-1.5rem)] rounded-lg bg-selected px-3 py-2 text-left"
              onclick={() => selectPrompt(p.id)} title="Daten dieses Prompts zeigen">
        {p.text}
        <span class="mt-0.5 block text-[0.7rem] text-faint">{when(p.ts)} · {p.agent}</span>
      </button>
      {#if p.answer}<div class="answer leading-relaxed">{@html markdown(p.answer)}</div>{/if}
    {/each}
    {#if !turns.length && !history.length}
      <p class="text-faint">Frag Chester nach Geodaten — was er holt und rechnet, erscheint links in der
        Liste und auf der Karte.</p>
      {#if !agents.some((a) => a.up)}
        <p class="text-xs text-faint">Kein Gateway läuft. Starte <code>./start.sh</code> (oder
          <code>./start_code.sh</code>, <code>./start_team.sh</code>).</p>
      {/if}
    {/if}
    {#each turns as t, i (i)}
      <div class="ml-6 rounded-lg bg-selected px-3 py-2">{t.prompt}</div>
      {#if t.plan.length}
        <div class="rounded-lg border border-line px-3 py-2 text-xs">
          <div class="mb-1 font-medium text-ink">
            Plan · {t.plan.filter((p) => p.status === 'completed').length}/{t.plan.length}
          </div>
          {#each t.plan as p, j (j)}
            <div class:font-semibold={p.status === 'in_progress'}
                 class:opacity-55={p.status === 'completed' || p.status === 'cancelled'}>
              {MARK[p.status ?? 'pending'] ?? '•'}
              {(p.status === 'in_progress' && p.active_form) || p.content}
            </div>
          {/each}
        </div>
      {/if}
      {#if t.steps.length}
        <div class="flex flex-wrap gap-1">
          {#each t.steps as s, j (j)}
            <!-- Without /verbose the gateway sends no tool_result: no mark then, not an endless "…" -->
            <span class="step" class:fail={s.ok === false}>{s.ok === null ? (t.busy ? '… ' : '') : s.ok ? '✓ ' : '✗ '}{s.name}</span>
          {/each}
        </div>
      {/if}
      {#if t.note}<div class="text-xs text-faint">{t.note}</div>{/if}
      {#if details && (t.steps.length || t.thinking || t.metrics)}
        <TurnDetails steps={t.steps} thinking={t.thinking} metrics={t.metrics} />
      {/if}
      {#if t.answer}<div class="answer leading-relaxed">{@html markdown(t.answer)}</div>{/if}
      {#if t.error}<div class="text-xs text-red-500">{t.error}</div>{/if}
      {#if t.busy}
        <div class="working flex items-center gap-3 rounded-lg border border-line px-3 py-2">
          <span class="avatar relative h-9 w-9 flex-none">
            <span class="ring absolute inset-0 rounded-full"></span>
            <img src="/chester.png" alt="" class="relative h-9 w-9 rounded-full" />
          </span>
          <span class="min-w-0 flex-1">
            <span class="block text-sm font-medium text-ink">
              {stopping ? 'Wird abgebrochen' : 'Chester arbeitet'}<span class="dots"><i>.</i><i>.</i><i>.</i></span>
            </span>
            <span class="block truncate text-xs text-faint tabular-nums">
              {elapsed(t)}{t.steps.length ? ` · ${t.steps[t.steps.length - 1].name}` : ' · denkt nach'}
            </span>
          </span>
          <button class="rounded border border-line px-2 py-0.5 text-xs text-red-500 hover:bg-hover disabled:opacity-50"
                  onclick={() => stop(t)} disabled={stopping}>Abbrechen</button>
        </div>
      {/if}
    {/each}
  </div>

  <div class="border-t border-line p-2">
    <textarea class="h-20 w-full resize-none rounded-md border border-line bg-canvas p-2 text-sm
                     outline-none placeholder:text-faint focus:border-accent"
              placeholder="z. B. Puffer von 500 m um die Schulen in Regensburg — ↑ holt frühere Prompts"
              bind:value={text}
              onkeydown={onKey} disabled={busy}></textarea>
  </div>
</aside>

<style>
  .agent { display: flex; align-items: center; gap: 0.35rem; border-radius: 0.375rem;
           padding: 0.2rem 0.55rem; font-size: 0.75rem; color: var(--color-muted); }
  .agent.on { background: var(--color-selected); color: var(--color-ink); }
  .agent:disabled:not(.on) { opacity: 0.4; cursor: not-allowed; }
  .working { background: var(--color-selected); }
  .avatar img { animation: bob 1.6s ease-in-out infinite; }
  .ring { background: var(--color-accent); animation: pulse 1.6s ease-out infinite; }
  .dots i { font-style: normal; animation: blink 1.2s infinite; }
  .dots i:nth-child(2) { animation-delay: 0.2s; }
  .dots i:nth-child(3) { animation-delay: 0.4s; }
  @keyframes bob { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-3px); } }
  @keyframes pulse { 0% { transform: scale(1); opacity: 0.55; } 100% { transform: scale(1.6); opacity: 0; } }
  @keyframes blink { 0%, 100% { opacity: 0.2; } 50% { opacity: 1; } }
  @media (prefers-reduced-motion: reduce) {
    .avatar img, .ring, .dots i { animation: none; }
  }
  .step { border: 1px solid var(--color-line); border-radius: 9999px; padding: 0 0.5rem;
          font-size: 0.7rem; color: var(--color-muted); }
  .step.fail { color: rgb(239 68 68); border-color: rgb(239 68 68 / 0.4); }
  .answer { overflow-wrap: anywhere; }  /* long workspace paths broke the panel's width */
  .answer :global(p) { margin: 0.4rem 0; }
  .answer :global(ul), .answer :global(ol) { margin: 0.4rem 0; padding-left: 1.2rem; list-style: disc; }
  .answer :global(table) { margin: 0.5rem 0; border-collapse: collapse; font-size: 0.75rem;
                           display: block; max-width: 100%; overflow-x: auto; }
  .answer :global(th), .answer :global(td) { border: 1px solid var(--color-line); padding: 0.2rem 0.45rem;
                                             text-align: left; vertical-align: top; }
  .answer :global(code) { font-size: 0.75rem; background: var(--color-hover); border-radius: 0.25rem;
                          padding: 0 0.25rem; overflow-wrap: anywhere; }
  .answer :global(strong) { color: var(--color-ink); }
</style>
