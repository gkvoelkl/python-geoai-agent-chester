<script lang="ts">
  // How the parts hang together (Phase UI.4): input data → prompt → output data, data → map.
  // Built from the relations (`/api/inventory` → `edges`, `maps`), laid out left to right by
  // dagre, drawn by Svelte Flow. A click selects like the list does; the selection and its
  // neighbours stay bright, the rest fades.
  import dagre from '@dagrejs/dagre'
  import { Background, Controls, SvelteFlow, type Edge, type Node } from '@xyflow/svelte'
  import '@xyflow/svelte/dist/style.css'
  import FitSelection from './FitSelection.svelte'
  import ProgramPanel from './ProgramPanel.svelte'
  import { selectDataset, selectMap, selectPrompt, ui } from './state.svelte'

  const W = 190, H = 46
  const DARK = window.matchMedia('(prefers-color-scheme: dark)').matches
  const COLOURS = { prompt: '#ca8a04', input: '#0ea5e9', output: '#0d9488', map: '#8b5cf6', none: '#9ca3af' }

  type Kind = keyof typeof COLOURS

  function short(text: string, n = 42): string {
    return text.length > n ? text.slice(0, n - 1) + '…' : text
  }

  const graph = $derived.by(() => {
    const inv = ui.inventory
    if (!inv) return { nodes: [] as Node[], edges: [] as Edge[] }
    const kinds = new Map<string, { label: string; kind: Kind }>()
    const links: [string, string, string][] = []
    for (const e of inv.edges ?? []) {
      const d = inv.datasets.find((x) => x.dataset === e.dataset)
      kinds.set(`d:${e.dataset}`, { label: d?.name ?? e.dataset, kind: (d?.role ?? 'none') as Kind })
      kinds.set(`p:${e.prompt}`, { label: short(inv.prompts[e.prompt]?.text ?? e.prompt), kind: 'prompt' })
      links.push(e.role === 'output' ? [`p:${e.prompt}`, `d:${e.dataset}`, e.tool]
                                     : [`d:${e.dataset}`, `p:${e.prompt}`, ''])
    }
    for (const m of inv.maps) {
      kinds.set(`m:${m.id}`, { label: m.name, kind: 'map' })
      // A map is made by its prompt — the edge puts it after the prompt, not beside it.
      if (kinds.has(`p:${m.prompt}`)) links.push([`p:${m.prompt}`, `m:${m.id}`, 'render_map'])
      for (const key of m.datasets) {
        if (!kinds.has(`d:${key}`)) {
          const d = inv.datasets.find((x) => x.dataset === key)
          kinds.set(`d:${key}`, { label: d?.name ?? key, kind: (d?.role ?? 'none') as Kind })
        }
        links.push([`d:${key}`, `m:${m.id}`, ''])
      }
    }
    const g = new dagre.graphlib.Graph()
    g.setGraph({ rankdir: 'LR', nodesep: 18, ranksep: 80 })
    g.setDefaultEdgeLabel(() => ({}))
    for (const id of kinds.keys()) g.setNode(id, { width: W, height: H })
    for (const [a, b] of links) g.setEdge(a, b)
    dagre.layout(g)
    const nodes: Node[] = [...kinds].map(([id, { label, kind }]) => {
      const p = g.node(id)
      return { id, position: { x: p.x - W / 2, y: p.y - H / 2 }, data: { label },
               style: `width:${W}px; border-left: 4px solid ${COLOURS[kind]}; font-size: 11px; text-align: left`,
               class: 'chester-node', draggable: false, connectable: false }
    })
    const edges: Edge[] = links.map(([source, target, tool], i) => ({
      id: `e${i}`, source, target, label: tool || undefined, labelStyle: 'font-size: 9px',
      animated: false, selectable: false }))
    return { nodes, edges }
  })

  // The selection and its direct neighbours stay bright.
  const selectedId = $derived.by(() => {
    const s = ui.selection
    if (!s) return null
    return s.kind === 'dataset' ? `d:${s.key}` : s.kind === 'map' ? `m:${s.id}` : `p:${s.id}`
  })
  const lit = $derived.by(() => {
    if (!selectedId) return null
    const near = new Set([selectedId])
    for (const e of graph.edges) {
      if (e.source === selectedId) near.add(e.target)
      if (e.target === selectedId) near.add(e.source)
    }
    return near
  })

  let nodes = $state.raw<Node[]>([])
  let edges = $state.raw<Edge[]>([])
  $effect(() => {
    nodes = graph.nodes.map((n) => ({ ...n, selected: n.id === selectedId,
                                      style: `${n.style}; opacity: ${!lit || lit.has(n.id) ? 1 : 0.25}` }))
    edges = graph.edges.map((e) => ({ ...e, style: `opacity: ${!lit || (lit.has(e.source) && lit.has(e.target)) ? 1 : 0.15}` }))
  })

  function open(id: string) {
    const rest = id.slice(2)
    if (id.startsWith('d:')) selectDataset(rest)
    else if (id.startsWith('p:')) selectPrompt(rest)
    else selectMap(rest)
  }
</script>

<div class="flex h-full w-full">
<div class="relative h-full min-w-0 flex-1">
  {#if graph.nodes.length}
    <SvelteFlow bind:nodes bind:edges fitView colorMode={DARK ? 'dark' : 'light'} minZoom={0.2}
                nodesDraggable={false} nodesConnectable={false} elementsSelectable={false}
                onnodeclick={({ node }) => open(node.id)} proOptions={{ hideAttribution: true }}>
      <Background gap={24} />
      <Controls showLock={false} />
      <FitSelection ids={lit ? [...lit] : null} />
    </SvelteFlow>
  {:else}
    <p class="p-4 text-sm text-faint">Noch keine Zusammenhänge — sie entstehen mit dem ersten Prompt,
      der Daten holt oder rechnet.</p>
  {/if}
</div>
<ProgramPanel />
</div>
