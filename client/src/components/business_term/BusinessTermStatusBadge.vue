<script setup lang="ts">
import type { BusinessTerm } from '../../services/businessTerms';
import TableOfContextStatusBadge from '../shared/TableOfContextStatusBadge.vue';

const props = defineProps<{ status: BusinessTerm['status'] }>();
</script>

<template>
  <TableOfContextStatusBadge
    :label="props.status === 'published' ? 'Published' : 'Draft'"
    :tone="props.status === 'published' ? 'success' : 'warning'"
    with-indicator
  />
</template>
