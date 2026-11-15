<script lang="ts">
  // What `/verbose` shows (2026-11-15): every tool call with its arguments and result, the
  // model's thinking, and what the turn cost. The gateway sends all of it to the UI's
  // session anyway (the chat switches verbose on for the plan); this only makes it visible.
  export interface Step { name: string; ok: boolean | null; args?: string; result?: string; seconds?: number }

  let { steps, thinking, metrics }: {
    steps: Step[]; thinking: string; metrics: Record<string, unknown> | null
  } = $props()

  function pretty(text: string | undefined, limit = 4000): string {
    if (!text) return ''
    try { text = JSON.stringify(JSON.parse(text), null, 2) } catch { /* not JSON: as it came */ }
    return text.length > limit ? text.slice(0, limit) + '\n… (gekürzt)' : text
  }

  const cost = $derived(metrics ? [
    metrics.duration != null ? `${Number(metrics.duration).toFixed(1)} s` : '',
    metrics.input_tokens != null ? `${metrics.input_tokens} Tokens rein` : '',
    metrics.output_tokens != null ? `${metrics.output_tokens} raus` : '',
    metrics.requests != null ? `${metrics.requests} Modellaufrufe` : '',
    metrics.model ? String(metrics.model) : '',
  ].filter(Boolean).join(' · ') : '')
</script>

<div class="space-y-1 rounded-lg border border-dashed border-line p-2 text-xs">
  {#if thinking}
    <details>
      <summary class="cursor-pointer text-faint">Denken ({thinking.length} Zeichen)</summary>
      <pre class="mt-1 max-h-60 overflow-auto whitespace-pre-wrap italic text-muted">{thinking}</pre>
    </details>
  {/if}
  {#each steps as s, i (i)}
    <details>
      <summary class="cursor-pointer">
        <span class:text-red-500={s.ok === false}>{s.ok === null ? '…' : s.ok ? '✓' : '✗'}</span>
        <span class="font-mono">{s.name}</span>
        {#if s.seconds != null}<span class="text-faint"> · {s.seconds.toFixed(1)} s</span>{/if}
      </summary>
      {#if s.args}<pre class="mt-1 max-h-48 overflow-auto rounded bg-hover p-1.5 font-mono">{pretty(s.args)}</pre>{/if}
      {#if s.result}<pre class="mt-1 max-h-60 overflow-auto rounded bg-hover p-1.5 font-mono">{pretty(s.result)}</pre>{/if}
    </details>
  {/each}
  {#if cost}<div class="pt-1 text-faint">{cost}</div>{/if}
</div>
