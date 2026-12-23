<script setup lang="ts">
import { computed } from 'vue';
import { Handle, Position } from '@vue-flow/core';
import type { LineageNode } from '../../services/generated/lineage_node';
import { LINEAGE_CANVAS_LAYOUT } from './lineageCanvasLayout';
import AssetTypeIcon from './AssetTypeIcon.vue';

const props = defineProps<{
  asset: LineageNode;
  focused: boolean;
  inspected: boolean;
  dimmed: boolean;
}>();

const catalogName = computed(() => props.asset.catalog?.name || '');
const parentContext = computed(() =>
  [props.asset.schema, props.asset.asset_type.code === 'column' ? props.asset.table : null]
    .filter((item) => item !== null)
    .map((item) => item?.name)
    .join('.'),
);
</script>

<template>
  <article
    class="lineage-asset-card"
    :data-asset-id="asset.id"
    :style="{ width: `${LINEAGE_CANVAS_LAYOUT.nodeWidth}px` }"
    :class="{
      'lineage-asset-card--focused': focused,
      'lineage-asset-card--inspected': inspected,
      'lineage-asset-card--dimmed': dimmed,
      'lineage-asset-card--inactive': asset.status !== 'active',
      'lineage-asset-card--column': asset.asset_type.code === 'column',
    }"
    :title="asset.external_qualified_name || asset.name"
  >
    <Handle type="target" :position="Position.Left" :connectable="false" />
    <h3 class="lineage-asset-card__name" :title="asset.name">
      <AssetTypeIcon :code="asset.asset_type.code" />
      <span
        ><template v-for="(part, i) in asset.name.split('_')" :key="i"
          ><template v-if="i">_<wbr /></template>{{ part }}</template
        ></span
      >
    </h3>
    <div class="lineage-namespace" :title="[catalogName, parentContext].filter(Boolean).join('.')">
      <span v-if="catalogName" class="lineage-asset-card__catalog">{{ catalogName }}</span
      ><template v-if="catalogName && parentContext">.<wbr /></template
      ><span v-if="parentContext" class="lineage-asset-card__context"
        ><template v-for="(part, i) in parentContext.split('_')" :key="i"
          ><template v-if="i">_<wbr /></template>{{ part }}</template
        ></span
      >
    </div>
    <span v-if="focused" class="lineage-current">Current asset</span>
    <span class="sr-only"
      >{{ asset.source_system?.name }} {{ asset.asset_type.name }} {{ asset.distance }}
      {{ asset.distance === 1 ? 'hop' : 'hops' }}</span
    >
    <Handle type="source" :position="Position.Right" :connectable="false" />
  </article>
</template>

<style scoped>
.lineage-asset-card {
  position: relative;
  display: grid;
  height: 100%;
  align-content: center;
  text-align: left;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--space-1);
  padding: var(--space-2);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  background: var(--bg-surface);
  color: var(--fg-primary);
  transition:
    opacity var(--motion) ease,
    border-color var(--motion) ease,
    box-shadow var(--motion) ease;
}
.lineage-asset-card :deep(.vue-flow__handle) {
  pointer-events: none;
  opacity: 0;
}
.lineage-asset-card--focused {
  border-color: var(--status-info);
  background: var(--status-info-bg);
  box-shadow: 0 0 0 1px var(--status-info);
}
.lineage-asset-card--inspected:not(.lineage-asset-card--focused) {
  border-color: var(--link-color);
  box-shadow: 0 0 0 3px var(--focus-ring-soft);
}
.lineage-asset-card--inactive {
  border-style: dashed;
}
.lineage-asset-card--dimmed {
  opacity: 0.38;
}

.lineage-current {
  position: absolute;
  top: 0;
  left: 50%;
  transform: translate(-50%, -55%);
  padding: 0 var(--space-2);
  background: var(--status-info);
  color: var(--bg-surface);
  border-radius: var(--radius-sm);
  font-size: var(--font-size-badge);
  white-space: nowrap;
}
.lineage-asset-card__name {
  display: flex;
  align-items: center;
  gap: var(--space-1);
  margin: 0;
  color: var(--fg-heading);
  font-size: var(--font-size-small);
  font-weight: var(--font-weight-semibold);
}
.lineage-asset-card__name :deep(.asset-type-icon) {
  /* Size the background from the glyph and equal padding so zoom keeps their centers aligned. */
  padding: var(--space-1);
  border-radius: 50%;
}
.lineage-asset-card__name span:last-child {
  overflow: hidden;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow-wrap: anywhere;
  line-height: 1.15;
}
.lineage-namespace {
  font-size: var(--font-size-caption);
  line-height: 1.15;
  color: var(--fg-secondary);
  overflow-wrap: anywhere;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
</style>
