<script setup lang="ts">
// Keep the character count separate from the field's accessible name.
defineProps<{
  field: string;
  label: string;
  value?: string;
  limit?: number;
  required?: boolean;
}>();
</script>

<template>
  <div class="editor-label-row">
    <label :for="field"
      >{{ label }}<span v-if="required" aria-hidden="true"> *</span
      ><span v-else class="optional"> (optional)</span></label
    >
    <span
      v-if="value !== undefined && limit !== undefined"
      :id="`${field}-count`"
      class="editor-count"
      >{{ value.length }} / {{ limit }}</span
    >
  </div>
</template>

<style scoped>
.editor-label-row {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: baseline;
  gap: var(--space-1);
}
label {
  color: var(--fg-primary);
  font-size: var(--font-size-small);
  font-weight: var(--font-weight-semibold);
}
label span {
  color: var(--status-danger);
}
label .optional,
.editor-count {
  color: var(--fg-secondary);
  font-size: var(--font-size-caption);
  font-weight: normal;
}
.editor-count {
  font-variant-numeric: tabular-nums;
}
</style>
