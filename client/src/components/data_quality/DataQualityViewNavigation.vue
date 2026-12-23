<script setup lang="ts">
import TableOfContextPageNavigation from '../shared/TableOfContextPageNavigation.vue';
import { viewReturnRoute } from '../../composables/usePersistentViewState';
defineProps<{ checks: boolean; datasets?: boolean }>();

// The page owns available sections, labels and business scope; navigation owns their controls.
const pageNavigationItems = () =>
  [
    { id: 'overview', label: 'Assets overview', href: viewReturnRoute('#data-quality') },
    { id: 'checks', label: 'Quality checks', href: viewReturnRoute('#data-quality/checks') },
    { id: 'datasets', label: 'Datasets', href: viewReturnRoute('#data-quality/datasets') },
  ].map((item) => ({ ...item, controlId: `quality-view-${item.id}` }));
</script>
<template>
  <!-- Share workspace navigation while reopening Checks without previous filters. -->
  <TableOfContextPageNavigation
    scope="page"
    aria-label="Data Quality views"
    :items="pageNavigationItems()"
    :active-id="datasets ? 'datasets' : checks ? 'checks' : 'overview'"
    mode="links"
  />
</template>
