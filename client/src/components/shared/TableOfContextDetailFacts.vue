<script setup lang="ts">
// Rows pair each label with its value. Grid columns group related facts above their values.
withDefaults(
  defineProps<{
    layout?: 'rows' | 'grid';
    columns?: 1 | 2 | 3 | 4;
    divided?: boolean;
  }>(),
  { layout: 'grid', columns: 1 },
);
</script>

<template>
  <dl
    class="detail-facts"
    :class="[`detail-facts--${layout}`, { 'detail-facts--divided': divided }]"
    :data-columns="layout === 'grid' ? columns : undefined"
  >
    <!-- Callers own each dt/dd pair so optional fields, profile links and badges stay semantic. -->
    <slot />
  </dl>
</template>

<style scoped>
.detail-facts {
  display: grid;
  min-width: 0;
  align-content: start;
  gap: var(--space-2);
  margin: 0;
  container: facts / inline-size;
}
.detail-facts :deep(> div) {
  display: grid;
  min-width: 0;
  align-content: start;
  align-items: start;
  gap: var(--space-1);
  grid-template-columns: minmax(0, 1fr);
}
.detail-facts--rows :deep(> div) {
  grid-template-columns: minmax(0, 2fr) minmax(0, 3fr);
  gap: var(--detail-card-gap);
}
.detail-facts--divided :deep(> div + div) {
  padding-block-start: var(--space-2);
  border-block-start: var(--border-width) solid var(--border-subtle);
}
.detail-facts--grid {
  grid-template-columns: repeat(var(--fact-columns, 1), minmax(0, 1fr));
  gap: var(--detail-card-gap);
}
.detail-facts[data-columns='2'] {
  --fact-columns: 2;
}
.detail-facts[data-columns='3'] {
  --fact-columns: 3;
}
.detail-facts[data-columns='4'] {
  --fact-columns: 4;
}

/* Use the space inside the card, including a narrow sidebar on a wide screen. */
@container facts (width < 50rem) {
  .detail-facts[data-columns='4'] :deep(> div) {
    grid-column: span 2;
  }
}
@container facts (width < 36rem) {
  .detail-facts[data-columns='3'] :deep(> div) {
    grid-column: 1 / -1;
  }
}
@container facts (width < 24rem) {
  .detail-facts--grid[data-columns] :deep(> div) {
    grid-column: 1 / -1;
  }
}
@container facts (width < 16rem) {
  .detail-facts--rows :deep(> div) {
    grid-template-columns: minmax(0, 1fr);
    gap: var(--space-1);
  }
}

/* Only direct facts receive the compact scale. Badges and authored content keep their own roles. */
.detail-facts :deep(> div > dt),
.detail-facts :deep(> div > dd) {
  min-width: 0;
  margin: 0;
  font-size: var(--font-size-small);
  line-height: var(--line-height-body);
  overflow-wrap: anywhere;
}
.detail-facts :deep(> div > dt) {
  color: var(--fg-secondary);
  font-weight: var(--font-weight-semibold);
}
.detail-facts :deep(> div > dd) {
  color: var(--fg-primary);
  font-weight: normal;
}
.detail-facts :deep(> div > dd.detail-facts__prose) {
  font-size: var(--font-size-body);
  white-space: pre-wrap;
}
.detail-facts :deep(dd > time),
.detail-facts :deep(dd > small) {
  color: var(--fg-secondary);
  font-size: var(--font-size-caption);
}
.detail-facts :deep(dd > small) {
  display: block;
  margin-top: var(--space-1);
}
.detail-facts :deep(a) {
  max-width: 100%;
  color: var(--link-color);
  text-decoration: none;
}
.detail-facts :deep(a:hover) {
  color: var(--link-hover);
  text-decoration: underline;
}
.detail-facts :deep(a:focus-visible) {
  outline: var(--focus-width) solid var(--focus-ring);
  outline-offset: var(--focus-offset);
}
.detail-facts :deep(dd > ul) {
  display: grid;
  gap: var(--space-2);
  margin: 0;
  padding-inline-start: var(--space-4);
}
</style>
