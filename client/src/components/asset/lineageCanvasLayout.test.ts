import { describe, expect, it } from 'vitest'
import type { LineageNode } from '../../services/generated/lineage_node'
import { lineageLanes } from './lineageCanvasLayout'

// Duplicate names under different namespaces must remain distinct graph identities.
function node(id: number, direction: LineageNode['direction'], distance: number): LineageNode {
  return {
    id,
    direction,
    distance,
    name: 'reports',
    display_name: null,
    status: 'active',
    asset_type: { id: 5, code: 'table', name: 'Table', icon: null },
    catalog: null,
    schema: null,
    source_system: null,
    table: null,
    external_qualified_name: null,
  }
}
const assets = [
  node(1, 'root', 0),
  node(2, 'upstream', 1),
  node(3, 'downstream', 1),
  node(4, 'downstream', 1),
  node(5, 'downstream', 2),
  node(6, 'downstream', 2),
  node(7, 'downstream', 3),
]
const edges = [
  [2, 1],
  [1, 3],
  [1, 4],
  [3, 5],
  [4, 6],
  [5, 7],
].map(([source_asset_id, target_asset_id], id) => ({
  id,
  source_asset_id,
  target_asset_id,
  metadata: null,
}))
describe('Lineage by hop', () => {
  it('orders lanes by distance and preserves every asset in the overview', () => {
    const lanes = lineageLanes(assets, edges, new Set(), Infinity)
    expect(lanes.map((lane) => lane.label)).toEqual([
      '1 hop upstream',
      'Current asset',
      '1 hop downstream',
      '2 hops downstream',
      '3 hops downstream',
    ])
    expect(
      lanes
        .flatMap((lane) => lane.shown)
        .map((item) => item.id)
        .sort(),
    ).toEqual([1, 2, 3, 4, 5, 6, 7])
  })
  it('restores connected parents when opening a distant lane', () => {
    const preview = lineageLanes(assets, edges, new Set(), 1)
    expect(preview.map((lane) => lane.shown.length)).toEqual([1, 1, 1, 1, 1])
    const opened = lineageLanes(assets, edges, new Set(['downstream2']), 1)
    expect(opened.map((lane) => lane.shown.length)).toEqual([1, 1, 2, 2, 1])
  })
  it('keeps search matches without inventing intermediate assets', () => {
    const result = lineageLanes([assets[6]], edges, new Set(), 5)
    expect(result.flatMap((lane) => lane.shown)).toEqual([assets[6]])
  })
})
