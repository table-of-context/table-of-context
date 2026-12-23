import type { LineageNode } from '../../services/generated/lineage_node'
import type { LineageEdge } from '../../services/generated/lineage_edge'

// Reserve room for a table name and a wrapped Unity Catalog namespace.
export const LINEAGE_CANVAS_LAYOUT = {
  nodeWidth: 222,
  nodeHeight: 104,
  layerGap: 44,
  siblingGap: 16,
  sidePadding: 14,
} as const

export function lineageLanes(
  assets: LineageNode[],
  edges: LineageEdge[],
  expanded: Set<string>,
  limit: number,
) {
  // Keep the API's actual distance, including one distinct lane for bidirectional assets.
  const byId = new Map(assets.map((asset) => [asset.id, asset]))
  const groups = new Map<string, LineageNode[]>()
  const neighbors = new Map<number, Set<number>>()
  for (const asset of assets) {
    const key = asset.direction + asset.distance
    const group = groups.get(key) ?? []
    group.push(asset)
    groups.set(key, group)
    neighbors.set(asset.id, new Set())
  }
  for (const edge of edges) {
    neighbors.get(edge.source_asset_id)?.add(edge.target_asset_id)
    neighbors.get(edge.target_asset_id)?.add(edge.source_asset_id)
  }
  const lanes = [...groups]
    .map(([key, members]) => {
      const { distance, direction } = members[0]
      const side = direction === 'both' ? 'both ways' : direction
      return {
        key,
        members,
        distance,
        order: direction === 'upstream' ? -distance : distance,
        label:
          direction === 'root'
            ? 'Current asset'
            : `${distance} ${distance === 1 ? 'hop' : 'hops'} ${side}`,
        shown: [] as LineageNode[],
      }
    })
    .sort((a, b) => a.distance - b.distance)

  // Prioritize connected branches. Opening a distant lane also reveals its path back to the root.
  const visible = new Set<number>()
  const parents = new Map<number, number>()
  // A directed parent must be one step closer to the current asset.
  const inward = new Map<number, number[]>()
  for (const edge of edges) {
    const source = byId.get(edge.source_asset_id)
    const target = byId.get(edge.target_asset_id)
    if (!source || !target) continue
    const [outer, inner] = source.distance > target.distance ? [source, target] : [target, source]
    if (
      outer.distance !== inner.distance + 1 ||
      (outer === source && outer.direction === 'downstream') ||
      (outer === target && outer.direction === 'upstream')
    )
      continue
    const candidates = inward.get(outer.id) ?? []
    candidates.push(inner.id)
    inward.set(outer.id, candidates)
  }
  for (const lane of lanes) {
    for (const node of lane.members) {
      const parent = inward.get(node.id)?.find((id) => visible.has(id))
      if (parent !== undefined) parents.set(node.id, parent)
    }
    lane.members.sort(
      (a, b) =>
        Number(parents.has(b.id)) - Number(parents.has(a.id)) ||
        (neighbors.get(b.id)?.size ?? 0) - (neighbors.get(a.id)?.size ?? 0) ||
        a.id - b.id,
    )
    for (const node of lane.members.slice(0, expanded.has(lane.key) ? Infinity : limit)) {
      visible.add(node.id)
    }
  }
  // Recover missing intermediate steps without looping through cyclic data flows.
  for (const id of visible) {
    const node = byId.get(id)
    if (!node || !node.distance || parents.has(id)) continue
    const parent = inward.get(id)?.[0]
    if (parent !== undefined) {
      visible.add(parent)
      parents.set(id, parent)
    }
  }
  for (const lane of lanes) {
    lane.shown = lane.members.filter((node) => visible.has(node.id))
  }
  // Align a real route through the starting asset, keeping edge direction intact.
  for (const direction of ['upstream', 'downstream']) {
    let node: LineageNode | undefined = lanes
      .filter((lane) => lane.members[0].direction === direction)
      .pop()?.shown[0]
    while (node) {
      const current = node
      const lane = lanes.find((item) => item.shown.includes(current))
      if (!lane) break
      lane.shown.splice(lane.shown.indexOf(node), 1)
      lane.shown.splice(Math.floor(lane.shown.length / 2), 0, node)
      const parent = parents.get(node.id)
      node = parent === undefined ? undefined : byId.get(parent)
    }
  }
  return lanes.sort((a, b) => a.order - b.order)
}
