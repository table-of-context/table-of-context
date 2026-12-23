<script setup lang="ts">
import { Circle, CircleAlert } from '@lucide/vue';
import TableOfContextStatusBadge from '../shared/TableOfContextStatusBadge.vue';

defineProps<{ critical: boolean; neutralLabel?: string }>();
</script>

<template>
  <TableOfContextStatusBadge
    :label="critical ? 'Critical' : (neutralLabel ?? 'Not critical')"
    :tone="critical ? 'danger' : 'neutral'"
    :title="
      critical
        ? 'The target is designated critical in the source context.'
        : 'Not designated critical on this relationship; this does not imply a formal assessment.'
    "
  >
    <template #leading
      ><component
        :is="critical ? CircleAlert : Circle"
        class="relationship-criticality-icon"
        aria-hidden="true"
    /></template>
  </TableOfContextStatusBadge>
</template>

<style scoped>
.relationship-criticality-icon {
  flex-shrink: 0;
  width: var(--icon-size-small);
  height: var(--icon-size-small);
}
</style>
