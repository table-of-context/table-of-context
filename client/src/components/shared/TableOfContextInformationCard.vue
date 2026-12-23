<script setup lang="ts">
defineProps<{ title: string; titleId?: string }>();
</script>

<template>
  <!-- Catalogue facts use the Business Term detail card's existing typography and spacing. -->
  <section
    class="table-of-context-information-card"
    :aria-label="titleId ? undefined : title"
    :aria-labelledby="titleId"
  >
    <h2 :id="titleId">{{ title }}</h2>
    <slot />
  </section>
</template>

<style scoped>
.table-of-context-information-card {
  min-width: 0;
  padding: var(--space-5);
  border: var(--border-width) solid var(--border-default);
  border-radius: var(--radius-card);
  background: var(--bg-surface);
}
.table-of-context-information-card h2 {
  margin: 0 0 var(--space-4);
  color: var(--fg-primary);
  font-size: var(--font-size-card-title);
  font-weight: var(--font-weight-card-title);
  line-height: var(--line-height-heading);
}
.table-of-context-information-card > :deep(p) {
  margin: 0;
  color: var(--fg-secondary);
  font-size: var(--font-size-body);
  line-height: 1.65;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
@media (max-width: 700px) {
  .table-of-context-information-card {
    padding: var(--space-4);
  }
}
</style>
<style scoped src="./information-card-content.css"></style>
