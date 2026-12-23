<script setup lang="ts">
import '../../styles/tables.css';

// Embedded inventories keep their card's frame and size columns to their content.
defineProps<{ label: string; compact?: boolean; embedded?: boolean; tableClass?: string }>();
</script>

<template>
  <div
    class="table-of-context-table-scroll"
    :class="{ 'table-of-context-table-scroll--embedded': embedded }"
    tabindex="0"
    role="region"
    :aria-label="label"
  >
    <table
      class="table-of-context-table"
      :class="[tableClass, { 'table-of-context-table--compact': compact }]"
    >
      <slot />
    </table>
  </div>
</template>

<style>
.table-of-context-table-scroll {
  /* Hidden action labels stay anchored inside their locally scrolling collection. */
  position: relative;
  max-width: 100%;
  overflow-x: auto;
  border: var(--border-width) solid var(--border-default);
  border-radius: var(--radius-card);
  background: var(--bg-surface);
  scrollbar-color: var(--border-default) transparent;
}
.table-of-context-table-scroll--embedded {
  min-width: 0;
  border: 0;
  border-radius: 0;
  background: transparent;
}
/* Only a standalone inventory needs the full browse-table minimum. */
:where(.table-of-context-table-scroll:not(.table-of-context-table-scroll--embedded))
  > .table-of-context-table {
  min-width: 900px;
  table-layout: fixed;
}
:where(.table-of-context-table-scroll:not(.table-of-context-table-scroll--embedded))
  > .table-of-context-table--compact {
  min-width: 760px;
}
</style>
