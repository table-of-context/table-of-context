<script setup lang="ts">
import { ref } from 'vue';
import { X } from '@lucide/vue';
import TableOfContextIcon from './TableOfContextIcon.vue';

withDefaults(
  defineProps<{
    id: string;
    label: string;
    placeholder: string;
    modelValue: string;
    disabled?: boolean;
    // Match the receiving directory or catalogue endpoint’s maximum search length.
    maxLength?: number;
    compact?: boolean;
    clearable?: boolean;
  }>(),
  { disabled: false, compact: false },
);

const emit = defineEmits<{ 'update:modelValue': [value: string] }>();
const searchInput = ref<HTMLInputElement | null>(null);
// Keep keyboard focus in search after its clear button disappears.
function clearSearch() {
  emit('update:modelValue', '');
  searchInput.value?.focus();
}
</script>

<template>
  <form
    class="domain-search"
    :class="{ 'domain-search--compact': compact }"
    role="search"
    @submit.prevent
  >
    <TableOfContextIcon name="search" />
    <label class="sr-only" :for="id">{{ label }}</label>
    <input
      ref="searchInput"
      :id="id"
      type="search"
      :value="modelValue"
      :placeholder="placeholder"
      :disabled="disabled"
      :maxlength="maxLength"
      @input="$emit('update:modelValue', ($event.target as HTMLInputElement).value)"
    />
    <!-- Search can be removed independently of selected filters and ordering. -->
    <button
      v-if="clearable && modelValue"
      class="icon-button domain-search__clear"
      type="button"
      aria-label="Clear search"
      :disabled="disabled"
      @click="clearSearch"
    >
      <X class="icon" aria-hidden="true" />
    </button>
    <slot />
  </form>
</template>

<style scoped>
.domain-search {
  display: flex;
  width: min(100%, 65rem);
  min-height: 56px;
  align-items: center;
  gap: var(--space-4);
  padding-inline: var(--space-5);
  border: 1px solid var(--border-default);
  border-radius: 10px;
  background: var(--bg-surface);
  color: var(--fg-secondary);
}

.domain-search:focus-within {
  border-color: var(--focus-ring);
  outline: var(--border-width) solid var(--focus-ring);
  outline-offset: var(--focus-offset);
}
.domain-search input {
  width: 100%;
  min-width: 0;
  min-height: var(--form-control-height);
  padding: var(--space-3) 0;
  border: 0;
  outline: 0;
  background: transparent;
  color: var(--fg-primary);
  font: inherit;
  font-size: var(--font-size-control);
}
.domain-search input::placeholder {
  /* Search hints must remain readable on the field surface in both themes. */
  color: var(--fg-secondary);
  opacity: 1;
}
.domain-search--compact {
  width: 100%;
  min-height: var(--catalog-control-height);
  gap: var(--space-2);
  padding-inline: var(--space-3);
  border-radius: var(--radius-md);
}
.domain-search--compact input {
  min-height: 40px;
  padding-block: var(--space-2);
  font-size: var(--font-size-small);
}
.domain-search--compact :deep(.icon) {
  width: 18px;
  height: 18px;
}
.domain-search__clear {
  width: var(--space-6);
  height: var(--space-6);
}
.domain-search:has(.domain-search__clear) input::-webkit-search-cancel-button {
  appearance: none;
}
</style>
