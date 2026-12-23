<script setup lang="ts">
withDefaults(
  defineProps<{
    label: string;
    tone?: 'neutral' | 'success' | 'warning' | 'danger' | 'info';
    withIndicator?: boolean;
  }>(),
  { tone: 'neutral', withIndicator: false },
);
</script>

<template>
  <span
    class="table-of-context-status-badge"
    :class="[
      `table-of-context-status-badge--${tone}`,
      { 'table-of-context-status-badge--with-indicator': withIndicator },
    ]"
  >
    <span
      v-if="withIndicator"
      class="table-of-context-status-badge__indicator"
      aria-hidden="true"
    />
    <slot name="leading" />
    {{ label }}
  </span>
</template>

<style scoped>
.table-of-context-status-badge {
  display: inline-flex;
  min-height: 24px;
  align-items: center;
  gap: var(--space-1);
  padding-inline: var(--space-2);
  border-radius: var(--radius-pill);
  font-size: var(--font-size-badge);
  font-weight: 600;
  white-space: nowrap;
}
.table-of-context-status-badge--with-indicator {
  gap: var(--space-2);
}
.table-of-context-status-badge__indicator {
  width: 6px;
  height: 6px;
  flex: 0 0 auto;
  border-radius: var(--radius-pill);
  background: currentColor;
}
.table-of-context-status-badge--neutral {
  background: var(--status-neutral-bg);
  color: var(--fg-primary);
}
.table-of-context-status-badge--success {
  background: var(--status-success-bg);
  color: var(--status-success);
}
.table-of-context-status-badge--warning {
  background: var(--status-warning-bg);
  color: var(--status-warning);
}
.table-of-context-status-badge--danger {
  background: var(--status-danger-bg);
  color: var(--status-danger);
}
.table-of-context-status-badge--info {
  background: var(--status-info-bg);
  color: var(--status-info);
}
</style>
