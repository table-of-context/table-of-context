<template>
  <!-- Keep the result count first and let each inventory supply its own actions. -->
  <div class="inventory-toolbar"><slot /></div>
</template>

<style scoped>
.inventory-toolbar,
:slotted(.inventory-actions) {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  min-width: 0;
  gap: var(--space-2) var(--space-3);
}
.inventory-toolbar {
  justify-content: space-between;
  min-height: var(--form-select-height);
}
:slotted(.inventory-count) {
  margin: 0;
  color: var(--fg-primary);
  font-size: var(--font-size-caption);
  font-weight: var(--font-weight-semibold);
  line-height: var(--line-height-body);
  font-variant-numeric: tabular-nums;
}
:slotted(.inventory-actions) {
  margin-inline-start: auto;
}
@media (max-width: 720px) {
  :slotted(.inventory-actions) {
    width: 100%;
    justify-content: space-between;
  }
}
</style>
