<script lang="ts">
  // Inside <SvelteFlow>: bring the selected chain into view — on a full cache the picked
  // prompt sat half below the edge (2026-11-14).
  import { useSvelteFlow } from '@xyflow/svelte'

  let { ids }: { ids: string[] | null } = $props()
  const flow = useSvelteFlow()

  $effect(() => {
    const nodes = ids?.map((id) => ({ id }))
    queueMicrotask(() =>
      nodes ? flow.fitView({ nodes, padding: 0.35, duration: 400, maxZoom: 1.4 })
            : flow.fitView({ duration: 400 }))
  })
</script>
