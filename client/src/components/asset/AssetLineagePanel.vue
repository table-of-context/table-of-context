<script setup lang="ts">
import TableOfContextPageNavigation from '../shared/TableOfContextPageNavigation.vue';
import TableOfContextDetailLayout from '../shared/TableOfContextDetailLayout.vue';
import { computed, onBeforeUnmount, ref, shallowRef, watch } from 'vue';
import {
  MarkerType,
  Position,
  VueFlow,
  type Edge,
  type Node,
  type VueFlowStore,
} from '@vue-flow/core';
import AssetTypeIcon from './AssetTypeIcon.vue';
import {
  ChevronLeft,
  ChevronRight,
  Info,
  Minus,
  Plus,
  Download,
  Expand,
  RotateCcw,
} from '@lucide/vue';
import {
  getAssetLineage,
  listAssetRelationships,
  type AssetRelationship,
} from '../../services/assets';
import { findAssetRelationshipType } from '../../services/assetRelationshipTypes';
import type { LineageGraphResponse } from '../../services/generated/lineage_graph_response';
import type { LineageNode } from '../../services/generated/lineage_node';
import { lineageWriteAccess } from '../../services/customLineage';
import TableOfContextPrimaryAction from '../shared/TableOfContextPrimaryAction.vue';
import AssetLineageGraphNode from './AssetLineageGraphNode.vue';
import { lineageTypeCounts } from './lineageTypeCounts';
import { lineageLanes, LINEAGE_CANVAS_LAYOUT as layout } from './lineageCanvasLayout';

const props = defineProps<{
  assetId: number;
  assetType: string;
  sourceSystemType?: string | null;
  fieldLevelSupported?: boolean;
}>();

// Offer creation only after the server confirms this starting asset's write scope.
const canCreate = ref(false);
void lineageWriteAccess(props.assetId)
  .then((allowed) => {
    canCreate.value = allowed;
  })
  .catch(() => {
    canCreate.value = false;
  });
function createCustomLineage() {
  // Preserve the initiating asset in the dedicated creation route.
  window.location.hash = `assets/${props.assetId}/lineage/create`;
}

type Direction = 'upstream' | 'downstream' | 'both';
type Level = 'table' | 'column';
type PanelTab = 'details' | 'columns';
interface GraphNodeData {
  asset: LineageNode;
  focused: boolean;
  inspected: boolean;
  dimmed: boolean;
}
type LineageGraphNode = Node<GraphNodeData> & { data: GraphNodeData };
// Keep the full graph available for export, search and overview.
const detailsOpen = ref(false);
const expanded = ref(new Set<string>());
const overview = ref(false);
const direction = ref<Direction>('both');
const depth = ref(3);
const level = ref<Level>(props.assetType === 'column' ? 'column' : 'table');
const graph = ref<LineageGraphResponse | null>(null);

const edges = shallowRef<Edge[]>([]);
const flow = shallowRef<VueFlowStore | null>(null);

const selectedNodeId = ref(String(props.assetId));
const selectedByUser = ref(false);
const hoveredNodeId = ref<string | null>(null);
const search = ref('');
const activePanelTab = ref<PanelTab>('details');

const columns = ref<AssetRelationship[]>([]);
const columnsOffset = ref(0);
const columnsTotal = ref(0);
const columnsLoading = ref(false);
const columnsError = ref('');
const loading = ref(false);
const error = ref('');
const fullscreen = ref(false);
const workspace = ref<HTMLElement | null>(null);
let requestNumber = 0;
let columnsRequestNumber = 0;
let canvasHasFit = false;
let nodesInitialized = false;
let controller: AbortController | undefined;

const selectedNode = computed(
  () => graph.value?.nodes.find((node) => String(node.id) === selectedNodeId.value) ?? null,
);
const matchingIds = computed(() => {
  const query = search.value.trim().toLocaleLowerCase();
  return new Set(
    (graph.value?.nodes ?? [])
      .filter((node) => {
        if (!query) return true;
        return [
          [node.catalog?.name, node.schema?.name, node.table?.name, node.name]
            .filter(Boolean)
            .join('.'),
          node.display_name,
          node.name,
          node.external_qualified_name,
          node.asset_type.name,
          node.source_system?.name,
          node.catalog?.display_name,
          node.catalog?.name,
          node.schema?.display_name,
          node.schema?.name,
          node.table?.display_name,
          node.table?.name,
        ]
          .filter(Boolean)
          .some((value) => typeof value === 'string' && value.toLocaleLowerCase().includes(query));
      })
      .map((node) => String(node.id)),
  );
});
// Use one lane per hop. Only search and overview bypass progressive expansion.
const lanes = computed(() =>
  lineageLanes(
    graph.value?.nodes.filter((node) => matchingIds.value.has(String(node.id))) ?? [],
    graph.value?.edges ?? [],
    expanded.value,
    overview.value || search.value.trim() ? Infinity : 5,
  ),
);
const pitch = layout.nodeWidth + layout.layerGap;
const rowHeight = layout.nodeHeight + layout.siblingGap;
const nodes = computed<LineageGraphNode[]>(() =>
  lanes.value.flatMap((lane, index) =>
    lane.shown.map((asset, row) => ({
      id: String(asset.id),
      type: 'default',
      position: { x: index * pitch, y: (row - (lane.shown.length - 1) / 2) * rowHeight },
      width: layout.nodeWidth,
      height: layout.nodeHeight,
      data: { asset, focused: asset.direction === 'root', inspected: false, dimmed: false },
      sourcePosition: Position.Right,
      targetPosition: Position.Left,
    })),
  ),
);
const visibleNodeIds = computed(() => new Set(nodes.value.map((node) => node.id)));
const viewport = computed(() => flow.value?.viewport.value ?? { x: 0, y: 0, zoom: 1 });
const graphWidth = computed(() =>
  Math.max(layout.nodeWidth, lanes.value.length * pitch - layout.layerGap),
);
const graphHeight = computed(
  () => Math.max(1, ...lanes.value.map((lane) => lane.shown.length)) * rowHeight,
);
const mapTop = computed(() => (layout.nodeHeight - graphHeight.value) / 2);
const mapView = computed(() => [0, mapTop.value, graphWidth.value, graphHeight.value].join(' '));
function reachableNodeIds(startIds: Set<string>, graphEdges: Edge[], reverse = false): Set<string> {
  const seen = new Set(startIds);
  const queue = [...startIds];
  for (let index = 0; index < queue.length; index += 1) {
    const current = queue[index];
    for (const edge of graphEdges) {
      const from = reverse ? edge.target : edge.source;
      const to = reverse ? edge.source : edge.target;
      if (from === current && !seen.has(to)) {
        seen.add(to);
        queue.push(to);
      }
    }
  }
  return seen;
}

const focusNodeIds = computed(
  () => new Set(nodes.value.filter((node) => node.data.focused).map((node) => node.id)),
);
const inspectedNodeId = computed(
  () => hoveredNodeId.value ?? (selectedByUser.value ? selectedNodeId.value : null),
);
const highlightedEdgeIds = computed(() => {
  if (!inspectedNodeId.value) {
    // Emphasize only actual links between the middle cards, never inferred relationships.
    const central = new Set(
      lanes.value.map((lane) => String(lane.shown[Math.floor((lane.shown.length - 1) / 2)]?.id)),
    );
    return new Set(
      edges.value
        .filter((edge) => central.has(edge.source) && central.has(edge.target))
        .map((edge) => edge.id),
    );
  }
  const focusIds = focusNodeIds.value;
  const inspectedIds = new Set([inspectedNodeId.value]);
  if (focusIds.has(inspectedNodeId.value)) {
    const fromFocus = reachableNodeIds(focusIds, edges.value);
    const toFocus = reachableNodeIds(focusIds, edges.value, true);
    return new Set(
      edges.value
        .filter(
          (edge) =>
            (fromFocus.has(edge.source) && fromFocus.has(edge.target)) ||
            (toFocus.has(edge.source) && toFocus.has(edge.target)),
        )
        .map((edge) => edge.id),
    );
  }

  const inspectedDownstream = reachableNodeIds(inspectedIds, edges.value);
  const inspectedUpstream = reachableNodeIds(inspectedIds, edges.value, true);
  const focusDownstream = reachableNodeIds(focusIds, edges.value);
  const focusUpstream = reachableNodeIds(focusIds, edges.value, true);
  return new Set(
    edges.value
      .filter(
        (edge) =>
          (inspectedDownstream.has(edge.source) && focusUpstream.has(edge.target)) ||
          (focusDownstream.has(edge.source) && inspectedUpstream.has(edge.target)),
      )
      .map((edge) => edge.id),
  );
});
const relatedNodeIds = computed(() => {
  if (!inspectedNodeId.value) return new Set(nodes.value.map((node) => node.id));
  const related = new Set([...focusNodeIds.value, inspectedNodeId.value]);
  for (const edge of edges.value) {
    if (highlightedEdgeIds.value.has(edge.id)) {
      related.add(edge.source);
      related.add(edge.target);
    }
  }
  return related;
});
const filteredNodes = computed<LineageGraphNode[]>(() =>
  nodes.value.map((node) => ({
    ...node,
    data: {
      ...node.data,
      inspected:
        (selectedByUser.value && node.id === selectedNodeId.value) ||
        node.id === hoveredNodeId.value,
      dimmed: !relatedNodeIds.value.has(node.id),
    },
  })),
);
const filteredEdges = computed<Edge[]>(() =>
  edges.value
    .filter(
      (edge) => visibleNodeIds.value.has(edge.source) && visibleNodeIds.value.has(edge.target),
    )
    .map((edge) => {
      const highlighted = highlightedEdgeIds.value.has(edge.id);
      return {
        ...edge,
        class: highlighted ? 'lineage-edge--highlighted' : 'lineage-edge--muted',
        style: {
          stroke: highlighted ? 'var(--status-info)' : 'var(--fg-muted)',
          strokeWidth: highlighted ? 2.5 : 1.25,
          opacity: highlighted ? 1 : 0.65,
        },
        markerEnd: {
          type: MarkerType.ArrowClosed,
          color: highlighted ? 'var(--status-info)' : 'var(--fg-muted)',
          width: 8,
          height: 8,
        },
      };
    }),
);
const lineageColumns = computed<
  {
    id: number;
    name: string;
    display_name: string | null;
    external_qualified_name: string | null;
  }[]
>(() => {
  const result: {
    id: number;
    name: string;
    display_name: string | null;
    external_qualified_name: string | null;
  }[] = [];
  for (const relationship of columns.value) {
    if (
      relationship.relationship_type.code !== 'contains' ||
      relationship.target_asset.asset_type?.code !== 'column'
    )
      continue;
    const column = relationship.target_asset;
    result.push({
      id: column.id,
      name: column.name,
      display_name: column.display_name,
      external_qualified_name: column.external_qualified_name ?? null,
    });
  }
  return result;
});

function nodeTitle(node: LineageNode): string {
  return node.display_name || node.name;
}

function setGraphEdges(response: LineageGraphResponse) {
  // Retain every provider edge even while a branch is folded.
  edges.value = response.edges.map((edge) => ({
    id: String(edge.id),
    source: String(edge.source_asset_id),
    target: String(edge.target_asset_id),
    type: 'default',
    sourcePosition: Position.Right,
    targetPosition: Position.Left,
    markerEnd: MarkerType.ArrowClosed,
    // Short edge labels stay readable between nodes; the scope notice spells out test-provider provenance.
    label:
      edge.metadata?.lineage_provider === 'Imported test lineage'
        ? 'Test'
        : edge.metadata?.lineage_provider === 'Unity Catalog declared dependencies'
          ? 'UC'
          : typeof edge.metadata?.lineage_provider === 'string'
            ? 'Import'
            : undefined,
  }));
}

function setFlow(flowStore: VueFlowStore) {
  flow.value = flowStore;
  fitCanvas();
}

function handleNodesInitialized() {
  nodesInitialized = true;
  fitCanvas();
}

function fitCanvas() {
  if (!flow.value || !nodesInitialized || canvasHasFit) return;
  const currentFlow = flow.value;
  const flowWidth = currentFlow.dimensions.value.width;
  const flowHeight = currentFlow.dimensions.value.height;
  if (flowWidth <= 0 || flowHeight <= 0 || nodes.value.length === 0) return;
  canvasHasFit = true;
  // Width is the primary constraint. Keep labels readable and allow panning on narrow screens.
  const widthZoom = (flowWidth - layout.sidePadding * 2) / graphWidth.value;
  const zoom = overview.value
    ? Math.min(1, widthZoom, (flowHeight - 24) / graphHeight.value)
    : Math.max(0.86, Math.min(1.15, widthZoom));
  const focusIndex = lanes.value.findIndex((lane) => lane.distance === 0);
  const center = focusIndex < 0 ? graphWidth.value / 2 : focusIndex * pitch + layout.nodeWidth / 2;
  const x =
    graphWidth.value * zoom <= flowWidth
      ? (flowWidth - graphWidth.value * zoom) / 2
      : flowWidth / 2 - center * zoom;
  void currentFlow.setViewport({ x, y: (flowHeight - layout.nodeHeight * zoom) / 2, zoom });
}

function fit(all: boolean) {
  // Fit all includes collapsed assets. Fit width returns to the previous branch selection.
  overview.value = all;
  canvasHasFit = false;
  fitCanvas();
}
function toggleLane(key: string) {
  // Keep the focused asset stationary while opening or closing neighbors.
  if (expanded.value.has(key)) expanded.value.delete(key);
  else expanded.value.add(key);
}
function navigateMap(event: MouseEvent) {
  // Convert the selected minimap location to graph coordinates.
  const map = event.currentTarget as SVGSVGElement;
  const matrix = map.getScreenCTM();
  if (!matrix) return;
  const point = new DOMPoint(event.clientX, event.clientY).matrixTransform(matrix.inverse());
  void flow.value?.setCenter(point.x, point.y, { zoom: viewport.value.zoom });
}

async function loadGraph() {
  const currentRequest = ++requestNumber;
  canvasHasFit = false;
  nodesInitialized = false;
  flow.value = null;
  controller?.abort();
  controller = new AbortController();
  loading.value = true;
  error.value = '';
  graph.value = null;
  expanded.value.clear();
  overview.value = false;
  hoveredNodeId.value = null;
  activePanelTab.value = 'details';
  edges.value = [];
  selectedNodeId.value = String(props.assetId);
  selectedByUser.value = false;
  columns.value = [];
  columnsTotal.value = 0;
  columnsRequestNumber += 1;
  try {
    const provider =
      props.sourceSystemType === 'unity_catalog' && level.value === 'table'
        ? 'databricks'
        : 'persisted';
    const response = await getAssetLineage(
      props.assetId,
      {
        direction: direction.value,
        depth: depth.value,
        level: level.value,
        provider,
      },
      controller.signal,
    );
    if (currentRequest !== requestNumber) return;
    graph.value = response;
    selectedNodeId.value = String(
      response.nodes.find((node) => node.direction === 'root')?.id ?? response.root_asset_id,
    );
    if (response.edges.length === 0) {
      edges.value = [];
      return;
    }
    setGraphEdges(response);
  } catch {
    if (currentRequest !== requestNumber || controller.signal.aborted) return;
    graph.value = null;

    edges.value = [];
    error.value = 'Technical lineage could not be loaded. Please try again.';
  } finally {
    if (currentRequest === requestNumber) loading.value = false;
  }
}

function inspectFocusedCard(event: KeyboardEvent) {
  // Vue Flow gives the keyboard focus to the wrapper around our card.
  const id = (event.target as HTMLElement).querySelector<HTMLElement>('[data-asset-id]')?.dataset
    .assetId;
  if (id) selectNode(id);
}
function selectNode(nodeId: string, userInitiated = true) {
  // Inspect the selected asset without changing the root of the data flow.
  selectedNodeId.value = nodeId;
  selectedByUser.value = userInitiated;
  if (userInitiated) detailsOpen.value = true;
  activePanelTab.value = 'details';
}

let containmentTypeId: number | undefined;
async function loadColumns(offset = columnsOffset.value) {
  if (!selectedNode.value || !['table', 'view'].includes(selectedNode.value.asset_type.code)) {
    columns.value = [];
    columnsTotal.value = 0;
    columnsOffset.value = 0;
    columnsError.value = '';
    return;
  }
  const currentRequest = ++columnsRequestNumber;
  columnsLoading.value = true;
  columnsError.value = '';
  try {
    // Data Flow edges are not columns; server pagination must count only containment links.
    if (containmentTypeId === undefined) {
      const type = await findAssetRelationshipType('contains');
      if (!type) throw new Error('Containment type is unavailable');
      containmentTypeId = type.id;
    }
    if (currentRequest !== columnsRequestNumber || !selectedNode.value) return;
    const result = await listAssetRelationships(selectedNode.value.id, {
      direction: 'outgoing',
      relationshipTypeIds: [containmentTypeId],
      limit: 25,
      offset,
    });
    if (currentRequest !== columnsRequestNumber) return;
    columns.value = result.items;
    columnsTotal.value = result.total;
    columnsOffset.value = offset;
  } catch {
    if (currentRequest !== columnsRequestNumber) return;
    columnsError.value = 'Columns for this asset could not be loaded.';
  } finally {
    if (currentRequest === columnsRequestNumber) columnsLoading.value = false;
  }
}

function exportGraph() {
  if (!graph.value) return;
  const file = new Blob([JSON.stringify(graph.value, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(file);
  const link = document.createElement('a');
  link.href = url;
  link.download = `asset-${props.assetId}-lineage.json`;
  link.click();
  URL.revokeObjectURL(url);
}

async function toggleFullscreen() {
  const container = workspace.value;
  if (!container) return;
  if (fullscreen.value && !document.fullscreenElement) {
    fullscreen.value = false;
    return;
  }
  try {
    if (document.fullscreenElement === container) {
      await document.exitFullscreen();
    } else {
      await container.requestFullscreen();
    }
  } catch {
    // Keep an expanded in-page workspace available when the browser denies native fullscreen.
    fullscreen.value = true;
  }
}

function updateFullscreen() {
  fullscreen.value = !!workspace.value && document.fullscreenElement === workspace.value;
}

watch(search, () => {
  // Return to the starting asset when clearing a search.
  if (!search.value.trim() && graph.value)
    selectNode(
      String(
        graph.value.nodes.find((node) => node.direction === 'root')?.id ??
          graph.value.root_asset_id,
      ),
      false,
    );
  fit(false);
});
watch([direction, depth, level], () => void loadGraph());
watch([selectedNodeId, activePanelTab], ([, tab]) => {
  if (tab === 'columns') {
    columnsOffset.value = 0;
    void loadColumns();
  }
});
watch(filteredNodes, (visibleNodes) => {
  if (!visibleNodes.length) {
    canvasHasFit = false;
    nodesInitialized = false;
    flow.value = null;
    return;
  }
  if (!visibleNodes.some((node) => node.id === selectedNodeId.value))
    selectNode(visibleNodes[0].id, false);
});
watch(
  () =>
    [flow.value?.dimensions.value.width ?? 0, flow.value?.dimensions.value.height ?? 0] as const,
  (dimensions, previousDimensions) => {
    if (
      !nodesInitialized ||
      (dimensions[0] === previousDimensions[0] && dimensions[1] === previousDimensions[1])
    )
      return;
    canvasHasFit = false;
    fitCanvas();
  },
);
watch(
  () => [props.assetId, props.assetType] as const,
  () => {
    graph.value = null;
    level.value = props.assetType === 'column' ? 'column' : 'table';
    void loadGraph();
  },
);
document.addEventListener('fullscreenchange', updateFullscreen);
onBeforeUnmount(() => {
  controller?.abort();
  document.removeEventListener('fullscreenchange', updateFullscreen);
});
void loadGraph();

// The page owns available sections, labels and business scope; navigation owns their controls.
const pageNavigationItems = computed(() =>
  [
    { id: 'details', label: 'Details' },
    ...(props.fieldLevelSupported !== false &&
    selectedNode.value &&
    ['table', 'view'].includes(selectedNode.value.asset_type.code)
      ? [{ id: 'columns', label: 'Columns' }]
      : []),
  ].map((item) => ({
    ...item,
    controlId: `lineage-tab-${item.id}`,
    panelId: `lineage-panel-${item.id}`,
  })),
);
</script>

<template>
  <section
    ref="workspace"
    @keydown.esc="fullscreen = false"
    class="lineage-workspace"
    :class="{ 'lineage-workspace--fullscreen': fullscreen }"
  >
    <header class="lineage-toolbar">
      <div class="lineage-title">
        <h2>Technical lineage</h2>
        <p v-if="graph">{{ graph.nodes.length }} assets · {{ graph.edges.length }} connections</p>
      </div>
      <div class="lineage-toolbar__actions">
        <button type="button" :aria-expanded="detailsOpen" @click="detailsOpen = !detailsOpen">
          <Info aria-hidden="true" /> Details
        </button>
        <TableOfContextPrimaryAction
          v-if="canCreate"
          label="Create custom lineage"
          @click="createCustomLineage"
        />
        <button type="button" :disabled="!graph || loading" @click="exportGraph">
          <Download aria-hidden="true" /> Export graph
        </button>
        <button type="button" :aria-pressed="fullscreen" @click="toggleFullscreen">
          <Expand aria-hidden="true" /> {{ fullscreen ? 'Exit expanded view' : 'Expand graph' }}
        </button>
      </div>
    </header>

    <div class="lineage-controls" aria-label="Lineage controls">
      <label>
        Direction
        <select v-model="direction" aria-label="Lineage direction">
          <option value="both">Upstream and downstream</option>
          <option value="upstream">Upstream</option>
          <option value="downstream">Downstream</option>
        </select>
      </label>
      <label>
        Depth
        <select v-model.number="depth" aria-label="Lineage depth">
          <option v-for="option in [1, 2, 3, 4, 5]" :key="option" :value="option">
            {{ option }} {{ option === 1 ? 'hop' : 'hops' }}
          </option>
        </select>
      </label>
      <label v-if="['table', 'view'].includes(assetType) && fieldLevelSupported !== false">
        Asset level
        <select v-model="level" aria-label="Lineage asset level">
          <option value="table">Tables &amp; views</option>
          <option value="column">Columns</option>
        </select>
      </label>
      <label class="lineage-controls__search">
        Search graph
        <input v-model="search" type="search" placeholder="Name, type, or source system" />
      </label>
      <button type="button" :disabled="loading" @click="loadGraph">
        <RotateCcw aria-hidden="true" /> Refresh
      </button>
    </div>

    <p v-if="graph?.truncated" class="lineage-truncated" role="status">
      This graph was shortened at the service limit. Reduce the depth or narrow the search to
      explore the available lineage.
    </p>

    <TableOfContextDetailLayout
      :sidebar="detailsOpen ? 'tools' : 'none'"
      collapse="navigation"
      joined
      class="lineage-layout"
    >
      <div class="lineage-graph-panel">
        <div v-if="loading" class="lineage-state" role="status">Loading technical lineage…</div>
        <div v-else-if="error" class="lineage-state" role="alert">
          <p>{{ error }}</p>
          <button type="button" @click="loadGraph">Retry</button>
        </div>
        <div v-else-if="graph && graph.edges.length === 0" class="lineage-state">
          <h3>No technical lineage recorded</h3>
          <p>No explicit data-flow relationships were found for this asset and level.</p>
        </div>
        <div v-else-if="graph && filteredNodes.length === 0" class="lineage-state">
          <h3>No matching assets</h3>
          <p>Try a different search term.</p>
        </div>
        <div
          v-else
          @keydown.enter="inspectFocusedCard"
          class="lineage-canvas"
          data-testid="technical-lineage-canvas"
        >
          <div class="lineage-lanes" role="group" aria-label="Lineage stages">
            <div
              v-for="(lane, i) in lanes"
              :key="lane.key"
              class="lineage-lane"
              :style="{
                left: viewport.x + (i * pitch + layout.nodeWidth / 2) * viewport.zoom + 'px',
                width: pitch * viewport.zoom + 'px',
              }"
            >
              <h3 v-if="viewport.zoom >= 0.65">{{ lane.label }}</h3>
              <span :title="lineageTypeCounts(lane.members)">{{ lane.members.length }}</span>
            </div>
          </div>
          <VueFlow
            class="lineage-flow"
            :nodes="filteredNodes"
            :edges="filteredEdges"
            :min-zoom="Math.min(0.25, 100 / graphHeight, 100 / graphWidth)"
            :pan-on-scroll="
              fullscreen || graphHeight * viewport.zoom > (flow?.dimensions.value.height ?? 0)
            "
            :zoom-on-scroll="false"
            :prevent-scrolling="fullscreen"
            :max-zoom="1.6"
            :nodes-draggable="false"
            aria-label="Technical lineage graph"
            @pane-ready="setFlow"
            @nodes-initialized="handleNodesInitialized"
            @node-click="({ node }) => selectNode(node.id)"
            @node-mouse-enter="hoveredNodeId = $event.node.id"
            @node-mouse-leave="hoveredNodeId = null"
          >
            <template #node-default="{ data }">
              <AssetLineageGraphNode
                :asset="data.asset"
                :focused="data.focused"
                :inspected="data.inspected"
                :dimmed="data.dimmed"
              />
            </template>
          </VueFlow>
          <div class="lineage-branches">
            <template v-for="(lane, i) in lanes" :key="lane.key">
              <button
                v-if="
                  !overview &&
                  !search.trim() &&
                  (lane.shown.length < lane.members.length || expanded.has(lane.key))
                "
                type="button"
                :aria-expanded="expanded.has(lane.key)"
                :aria-label="(expanded.has(lane.key) ? 'Collapse ' : 'Expand ') + lane.label"
                :style="{
                  left: viewport.x + (i * pitch + layout.nodeWidth / 2) * viewport.zoom + 'px',
                }"
                @click="toggleLane(lane.key)"
              >
                {{
                  expanded.has(lane.key)
                    ? 'Show fewer'
                    : '+ ' + (lane.members.length - lane.shown.length) + ' more'
                }}
              </button>
            </template>
          </div>
          <div class="lineage-tools">
            <button type="button" aria-label="Zoom out" @click="flow?.zoomOut()"><Minus /></button>
            <span>{{ Math.round(viewport.zoom * 100) }}%</span>
            <button type="button" aria-label="Zoom in" @click="flow?.zoomIn()"><Plus /></button>
            <button type="button" @click="fit(false)">Fit width</button>
            <button type="button" @click="fit(true)">Fit all</button>
            <svg
              v-if="flow"
              class="lineage-map"
              :viewBox="mapView"
              aria-label="Lineage overview"
              role="img"
              @click="navigateMap"
            >
              <rect
                v-for="node in nodes"
                :key="node.id"
                :x="node.position.x"
                :y="node.position.y"
                :width="layout.nodeWidth"
                :height="layout.nodeHeight"
                :fill="node.data.focused ? 'var(--status-info)' : 'var(--border-default)'"
              />
              <rect
                :x="-viewport.x / viewport.zoom"
                :y="-viewport.y / viewport.zoom"
                :width="flow.dimensions.value.width / viewport.zoom"
                :height="flow.dimensions.value.height / viewport.zoom"
                fill="none"
                stroke="var(--status-info)"
                vector-effect="non-scaling-stroke"
              />
            </svg>
          </div>
        </div>
      </div>

      <aside v-if="detailsOpen" class="lineage-details" aria-label="Selected asset details">
        <TableOfContextPageNavigation
          scope="section"
          as="div"
          v-if="selectedNode"
          class="lineage-details__tabs"
          aria-label="Asset detail sections"
          :items="pageNavigationItems"
          :active-id="activePanelTab"
          mode="tabs"
          @select="(id) => (activePanelTab = id as typeof activePanelTab)"
        />
        <section
          v-if="selectedNode && activePanelTab === 'details'"
          id="lineage-panel-details"
          role="tabpanel"
          tabindex="0"
          aria-labelledby="lineage-tab-details"
        >
          <h3>
            <AssetTypeIcon :code="selectedNode.asset_type.code" />{{ nodeTitle(selectedNode) }}
          </h3>
          <p>
            {{ selectedNode.asset_type.name }} ·
            <span :class="{ 'lineage-active': selectedNode.status === 'active' }">{{
              selectedNode.status === 'active' ? 'Active' : selectedNode.status
            }}</span>
          </p>
          <dl>
            <div v-if="selectedNode.external_qualified_name">
              <dt>Qualified name</dt>
              <dd>{{ selectedNode.external_qualified_name }}</dd>
            </div>
            <div v-if="selectedNode.source_system">
              <dt>Source system</dt>
              <dd>{{ selectedNode.source_system.name }}</dd>
            </div>
            <div v-if="selectedNode.catalog">
              <dt>Catalog</dt>
              <dd>{{ selectedNode.catalog.name }}</dd>
            </div>
            <div v-if="selectedNode.schema">
              <dt>Schema</dt>
              <dd>{{ selectedNode.schema.name }}</dd>
            </div>
            <div v-if="selectedNode.table">
              <dt>Table</dt>
              <dd>{{ selectedNode.table.name }}</dd>
            </div>
            <div>
              <dt>Lineage distance</dt>
              <dd>
                {{ selectedNode.distance }} {{ selectedNode.distance === 1 ? 'hop' : 'hops' }}
              </dd>
            </div>
          </dl>
          <a class="lineage-details__asset-link" :href="`#assets/${selectedNode.id}`">
            Open data asset
          </a>
        </section>
        <section
          v-else-if="selectedNode && activePanelTab === 'columns'"
          id="lineage-panel-columns"
          role="tabpanel"
          tabindex="0"
          aria-labelledby="lineage-tab-columns"
        >
          <h3>Columns</h3>
          <p v-if="columnsLoading" role="status">Loading columns…</p>
          <p v-else-if="columnsError" role="alert">{{ columnsError }}</p>
          <p v-else-if="!lineageColumns.length">
            No column assets were found among these outgoing relationships.
          </p>
          <ul v-else>
            <li v-for="column in lineageColumns" :key="column.id">
              <a :href="`#assets/${column.id}`">{{ column.display_name || column.name }}</a>
              <span>{{ column.external_qualified_name || 'Column asset' }}</span>
            </li>
          </ul>
          <div v-if="columnsTotal > 25" class="lineage-columns-pagination">
            <button
              type="button"
              :disabled="columnsLoading || columnsOffset <= 0"
              @click="loadColumns(Math.max(0, columnsOffset - 25))"
            >
              <ChevronLeft aria-hidden="true" /> Previous
            </button>
            <span>
              Outgoing relationships {{ columnsOffset + 1 }}–{{
                Math.min(columnsOffset + 25, columnsTotal)
              }}
              of {{ columnsTotal }}
            </span>
            <button
              type="button"
              :disabled="columnsLoading || columnsOffset + 25 >= columnsTotal"
              @click="loadColumns(columnsOffset + 25)"
            >
              Next <ChevronRight aria-hidden="true" />
            </button>
          </div>
        </section>
        <p v-else class="lineage-details__empty">Select a node to inspect its details.</p>
        <p v-if="graph" class="lineage-details__root">
          Starting asset: {{ graph.root_asset.display_name || graph.root_asset.name }}
        </p>
      </aside>
    </TableOfContextDetailLayout>
  </section>
</template>

<style>
@import '@vue-flow/core/dist/style.css';
@import '@vue-flow/core/dist/theme-default.css';
</style>

<style scoped>
.lineage-workspace {
  min-width: 0;
  overflow: hidden;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-card);
  background: var(--bg-surface);
  color: var(--fg-primary);
}
.lineage-workspace--fullscreen {
  position: fixed;
  inset: 0;
  z-index: var(--z-modal, 1000);
  overflow: auto;
  display: flex;
  flex-direction: column;
  padding: var(--space-4);
  background: var(--bg-canvas);
}
.lineage-title,
.lineage-toolbar,
.lineage-toolbar__actions,
.lineage-controls {
  display: flex;
  align-items: center;
  gap: var(--space-3);
}
.lineage-toolbar,
.lineage-title,
.lineage-toolbar__actions {
  flex-wrap: wrap;
}
.lineage-toolbar {
  justify-content: space-between;
  padding: var(--space-4);
  border-bottom: 1px solid var(--border-subtle);
}
.lineage-toolbar h2,
.lineage-toolbar p {
  margin: 0;
}
.lineage-toolbar h2,
.lineage-details h3 {
  color: var(--fg-heading);
  font-size: var(--font-size-card-title);
}
.lineage-toolbar p,
.lineage-details p {
  margin-top: var(--space-1);
  color: var(--fg-muted);
  font-size: var(--font-size-caption);
}
.lineage-toolbar__actions button:not(.create-button),
.lineage-controls button,
.lineage-tools button,
.lineage-branches button {
  display: inline-flex;
  min-height: 36px;
  align-items: center;
  gap: var(--space-2);
  padding-inline: var(--space-3);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-sm);
  background: var(--bg-surface);
  color: var(--fg-primary);
  font-size: var(--font-size-caption);
}
.lineage-toolbar__actions button:not(.create-button):hover:not(:disabled),
.lineage-controls button:hover:not(:disabled) {
  border-color: var(--border-hover);
  background: var(--bg-subtle);
  color: var(--fg-heading);
}
.lineage-toolbar__actions button:not(.create-button):disabled,
.lineage-controls button:disabled {
  opacity: var(--disabled-opacity);
}
.lineage-toolbar svg,
.lineage-controls svg {
  width: var(--icon-size-small);
  height: var(--icon-size-small);
}
.lineage-controls {
  flex-wrap: wrap;
  padding: var(--space-3) var(--space-4);
  background: var(--bg-canvas);
}
.lineage-controls label {
  display: grid;
  gap: var(--space-1);
  color: var(--fg-secondary);
  font-size: var(--font-size-badge);
}
.lineage-controls select,
.lineage-controls input {
  min-height: 38px;
  min-width: 150px;
  padding-inline: var(--space-2);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-sm);
  background: var(--bg-surface);
  color: var(--fg-primary);
  font: inherit;
  font-size: var(--font-size-caption);
}
.lineage-controls__search {
  flex: 1 1 220px;
}
.lineage-controls__search input {
  width: 100%;
}
.lineage-controls > button {
  min-height: 38px;
  align-self: flex-end;
}
.lineage-layout {
  min-height: 560px;
}
.lineage-graph-panel {
  position: relative;
  min-width: 0;
  min-height: 560px;
  background: var(--bg-surface);
}

.lineage-canvas {
  min-width: 0;
  overflow: hidden;
  background: var(--bg-surface);
}
.lineage-lanes,
.lineage-branches {
  position: relative;
  overflow: hidden;
  height: 44px;
}
.lineage-lane,
.lineage-branches button {
  position: absolute;
  transform: translateX(-50%);
  white-space: nowrap;
}
.lineage-lane,
.lineage-tools,
.lineage-details h3 {
  display: flex;
  align-items: center;
  gap: var(--space-2);
}
.lineage-lane {
  height: 100%;
  justify-content: center;
}
.lineage-lane h3 {
  margin: 0;
  color: var(--fg-heading);
  font-size: var(--font-size-small);
}
.lineage-lane span {
  background: var(--status-info-bg);
  color: var(--status-info);
  padding: var(--space-half) var(--space-2);
  border-radius: var(--radius-md);
  font-size: var(--font-size-caption);
}
.lineage-flow {
  width: 100%;
  height: clamp(600px, calc(100dvh - 340px), 920px);
  background: radial-gradient(var(--border-subtle) 1px, transparent 1px) 0 0/16px 16px;
}
.lineage-workspace--fullscreen .lineage-flow {
  height: calc(100dvh - 340px);
  min-height: 360px;
}
.lineage-tools {
  padding: var(--space-2) var(--space-4);
  border-top: 1px solid var(--border-subtle);
  font-size: var(--font-size-caption);
  flex-wrap: wrap;
}
.lineage-tools button svg {
  width: var(--icon-size-small);
  height: var(--icon-size-small);
}
.lineage-tools button:hover,
.lineage-branches button:hover {
  background: var(--status-info-bg);
}
.lineage-branches button {
  color: var(--status-info);
  font-weight: var(--font-weight-semibold);
  top: var(--space-1);
}
.lineage-map {
  margin-left: auto;
  width: 160px;
  height: 48px;
  cursor: crosshair;
}
.lineage-details h3 :deep(.asset-type-icon) {
  border-radius: 50%;
}
.lineage-active::before {
  display: inline-block;
  content: '';
  background: var(--status-success);
  border-radius: 50%;
  width: var(--space-2);
  height: var(--space-2);
  margin-right: var(--space-1);
}
.lineage-flow :deep(.vue-flow__node) {
  padding: 0;
  border: 0;
  background: transparent;
  box-shadow: none;
}
.lineage-flow :deep(.vue-flow__node.selected) {
  box-shadow: none;
}
/* Imported provider labels stay readable in both installation themes. */
.lineage-flow :deep(.vue-flow__edge-text) {
  fill: var(--fg-primary);
  font-size: var(--font-size-caption);
}
.lineage-flow :deep(.vue-flow__edge-textbg) {
  fill: var(--bg-surface);
}
.lineage-flow :deep(.vue-flow__edge-path) {
  stroke: var(--fg-muted);
  stroke-width: 1.25;
}
.lineage-flow :deep(.vue-flow__edge.animated .vue-flow__edge-path) {
  animation: none;
}
.lineage-details {
  min-width: 0;
  padding: var(--space-4);
  border-left: 1px solid var(--border-default);
  background: var(--bg-surface);
}

.lineage-details h3 {
  margin: 0;
  overflow-wrap: anywhere;
}
.lineage-details__asset-link {
  display: inline-flex;
  margin-top: var(--space-4);
}
.lineage-columns-pagination,
.lineage-columns-pagination button {
  display: flex;
  align-items: center;
  gap: var(--space-2);
}
.lineage-columns-pagination {
  justify-content: space-between;
  padding-top: var(--space-3);
  border-top: 1px solid var(--border-subtle);
  color: var(--fg-muted);
  font-size: var(--font-size-badge);
}
.lineage-columns-pagination button {
  min-height: 36px;
  padding-inline: var(--space-1);
  background: transparent;
  color: var(--link-color);
  font-size: var(--font-size-badge);
}
.lineage-columns-pagination button:disabled {
  color: var(--fg-secondary);
}
.lineage-details dl {
  display: grid;
  gap: var(--space-3);
  margin-top: var(--space-4);
}
.lineage-details dt,
.lineage-details dd,
.lineage-details li span {
  font-size: var(--font-size-badge);
  overflow-wrap: anywhere;
}
.lineage-details dt {
  color: var(--fg-muted);
}
.lineage-details dd {
  margin: var(--space-1) 0 0;
  color: var(--fg-primary);
}
.lineage-details ul {
  display: grid;
  gap: var(--space-3);
  padding: 0;
  margin: var(--space-3) 0;
  list-style: none;
}
.lineage-details li {
  display: grid;
  gap: var(--space-1);
}
.lineage-details a {
  color: var(--link-color);
  font-size: var(--font-size-caption);
  overflow-wrap: anywhere;
}
.lineage-details li span {
  color: var(--fg-muted);
}
.lineage-details__root {
  padding-top: var(--space-3);
  border-top: 1px solid var(--border-subtle);
}
.lineage-details__empty {
  padding-block: var(--space-5);
  text-align: center;
}
.lineage-state {
  display: grid;
  min-height: 560px;
  align-content: center;
  justify-items: center;
  padding: var(--space-5);
  color: var(--fg-secondary);
  text-align: center;
}
.lineage-state h3,
.lineage-state p {
  margin: var(--space-2);
}
.lineage-state button {
  margin-top: var(--space-2);
}
.lineage-truncated {
  padding: var(--space-3) var(--space-4);
  margin: 0;
  background: var(--status-warning-bg);
  color: var(--status-warning);
  font-size: var(--font-size-caption);
}
.lineage-workspace:focus-within,
.lineage-workspace button:focus-visible,
.lineage-workspace select:focus-visible,
.lineage-workspace input:focus-visible,
.lineage-workspace a:focus-visible {
  outline: var(--focus-width) solid var(--focus-ring);
  outline-offset: var(--focus-offset);
}
@media (max-width: 900px) {
  .lineage-details {
    border-top: 1px solid var(--border-default);
    border-left: 0;
  }
}
@media (max-width: 640px) {
  /* Leave room for the current asset above the fold on a phone. */
  .lineage-workspace--fullscreen {
    padding: var(--space-1);
  }
  .lineage-toolbar,
  .lineage-controls {
    padding: var(--space-2);
    gap: var(--space-2);
  }
  .lineage-title,
  .lineage-toolbar__actions {
    gap: var(--space-1);
  }
  .lineage-title p {
    font-size: var(--font-size-badge);
  }
  .lineage-toolbar__actions button:not(.create-button) {
    padding-inline: var(--space-1);
    gap: var(--space-1);
    font-size: var(--font-size-badge);
  }
  .lineage-toolbar__actions svg {
    display: none;
  }
  .lineage-controls {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(100px, 32%);
  }
  .lineage-controls label,
  .lineage-controls select,
  .lineage-controls input {
    width: 100%;
    min-width: 0;
  }
  .lineage-controls__search {
    grid-row: 3;
    grid-column: 1;
  }
  .lineage-controls label:has([aria-label='Lineage asset level']) {
    grid-column: 1/-1;
  }
  .lineage-controls button {
    grid-row: 3;
    grid-column: 2;
    justify-content: center;
    padding-inline: var(--space-1);
  }
  .lineage-workspace--fullscreen .lineage-flow {
    height: calc(100dvh - 430px);
  }
  .lineage-layout {
    min-height: 0;
  }
  .lineage-graph-panel,
  .lineage-state {
    min-height: 420px;
  }
  .lineage-map {
    display: none;
  }
  .lineage-tools {
    padding: var(--space-1);
    gap: var(--space-1);
  }
  .lineage-tools button {
    padding-inline: var(--space-2);
  }
}
</style>
