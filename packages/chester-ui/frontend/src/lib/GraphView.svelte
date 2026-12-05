<script lang="ts">
  // How the parts hang together (Phase UI.4): input data → prompt → output data, data → map.
  // Built from the relations (`/api/inventory` → `edges`, `maps`), laid out left to right by
  // dagre, drawn by Svelte Flow. A click selects like the list does; the selection and its
  // neighbours stay bright, the rest fades.
  import dagre from '@dagrejs/dagre'
  import { Background, Controls, Position, SvelteFlow, type Edge, type Node } from '@xyflow/svelte'
  import '@xyflow/svelte/dist/style.css'
  import FitSelection from './FitSelection.svelte'
  import { DARK } from './theme'
  import ProgramPanel from './ProgramPanel.svelte'
  import { selectDataset, selectMap, selectPrompt, ui } from './state.svelte'

  const W = 220, H = 52
  const COLOURS = { prompt: '#ca8a04', input: '#0ea5e9', output: '#0d9488', map: '#8b5cf6', none: '#9ca3af' }

  type Kind = keyof typeof COLOURS

  function short(text: string, n = 42): string {
    return text.length > n ? text.slice(0, n - 1) + '…' : text
  }

  // Positions the user gave by dragging; kept while the page is open.
  const moved = new Map<string, { x: number; y: number }>()
  // The panel's size picks the layout direction.
  let size = $state({ w: 800, h: 600 })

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
    // Lay out both ways and keep the one that shows largest in the panel: a long chain reads
    // top-down in a tall panel, a fan of 14 outputs left-right. One fixed direction squeezed
    // a five-step chain into a thin strip of unreadable boxes (2026-11-15).
    const layout = (rankdir: 'LR' | 'TB') => {
      const g = new dagre.graphlib.Graph()
      g.setGraph({ rankdir, nodesep: 36, ranksep: rankdir === 'LR' ? 120 : 70, marginx: 20, marginy: 20 })
      g.setDefaultEdgeLabel(() => ({}))
      for (const id of kinds.keys()) g.setNode(id, { width: W, height: H })
      for (const [a, b] of links) g.setEdge(a, b)
      dagre.layout(g)
      const { width = 1, height = 1 } = g.graph()
      return { g, rankdir, scale: Math.min(size.w / width, size.h / height) }
    }
    const [lr, tb] = [layout('LR'), layout('TB')]
    const { g, rankdir } = tb.scale > lr.scale ? tb : lr
    const across = rankdir === 'LR'
    const nodes: Node[] = [...kinds].map(([id, { label, kind }]) => {
      const p = g.node(id)
      // A box the user dragged keeps its place; the layout only places the others.
      return { id, position: moved.get(id) ?? { x: p.x - W / 2, y: p.y - H / 2 }, data: { label },
               // Edges leave and enter along the layout's direction; the default top/bottom
               // handles looped every left-right edge around its boxes (2026-11-15).
               sourcePosition: across ? Position.Right : Position.Bottom,
               targetPosition: across ? Position.Left : Position.Top,
               style: `width:${W}px; border-left: 4px solid ${COLOURS[kind]}; font-size: 13px; text-align: left`,
               class: 'chester-node', draggable: true, connectable: false }
    })
    const edges: Edge[] = links.map(([source, target, tool], i) => ({
      id: `e${i}`, source, target, label: tool || undefined, labelStyle: 'font-size: 11px',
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
                                      position: moved.get(n.id) ?? n.position,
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
<div class="relative h-full min-w-0 flex-1" bind:clientWidth={size.w} bind:clientHeight={size.h}>
  {#if graph.nodes.length}
    <SvelteFlow bind:nodes bind:edges fitView colorMode={DARK ? 'dark' : 'light'} minZoom={0.2}
                nodesDraggable={true} nodesConnectable={false} elementsSelectable={false}
                onnodedragstop={({ targetNode }) => { if (targetNode) moved.set(targetNode.id, { ...targetNode.position }) }}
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
