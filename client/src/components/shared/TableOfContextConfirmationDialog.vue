<script setup lang="ts">
import { onBeforeUnmount, ref, useId, watchPostEffect } from 'vue';
import { useDialogScrollLock } from '../../composables/useDialogScrollLock';
import './table-of-context-dialog.css';
import './dialog-controls.css';
const props = defineProps<{
  open: boolean;
  title: string;
  message: string;
  confirmLabel: string;
  cancelLabel?: string;
  danger?: boolean;
  dialogClass?: string;
  confirmDisabled?: boolean;
  busy?: boolean;
  deferClose?: boolean;
  error?: string;
  wide?: boolean;
}>();
const emit = defineEmits<{ decide: [accepted: boolean] }>();
const dialog = ref<HTMLDialogElement | null>(null);
const cancel = ref<HTMLButtonElement | null>(null);
useDialogScrollLock(() => props.open);
const titleId = useId();
function cycleFocus(event: KeyboardEvent) {
  // Rich confirmations may include review links and pagination as well as their decision buttons.
  const controls = [
    ...(dialog.value?.querySelectorAll<HTMLElement>(
      'button:not(:disabled), a[href], input:not(:disabled), select:not(:disabled), [tabindex="0"]',
    ) ?? []),
  ];
  if (event.shiftKey && document.activeElement === controls[0]) {
    event.preventDefault();
    controls[controls.length - 1]?.focus();
  } else if (!event.shiftKey && document.activeElement === controls[controls.length - 1]) {
    event.preventDefault();
    controls[0]?.focus();
  }
}
function decide(accepted: boolean) {
  // A failed deletion needs the same warning and retry action after the request finishes.
  if (props.busy || (accepted && props.confirmDisabled)) return;
  if (!accepted || !props.deferClose) dialog.value?.close();
  emit('decide', accepted);
}
watchPostEffect(() => {
  // After a failed write the disabled buttons become available again. Restore the safe choice.
  if (!props.open) {
    dialog.value?.close();
    return;
  }
  if (!dialog.value?.open) dialog.value?.showModal();
  if (!props.busy) cancel.value?.focus();
});
onBeforeUnmount(() => dialog.value?.close());
</script>
<template>
  <Teleport to="body">
    <dialog
      ref="dialog"
      class="table-of-context-confirmation-dialog"
      :class="[dialogClass, { 'table-of-context-confirmation-dialog--wide': wide }]"
      :aria-labelledby="titleId"
      :aria-describedby="`${titleId}-description`"
      :aria-busy="busy"
      @cancel.prevent="decide(false)"
      @keydown.tab="cycleFocus"
    >
      <header class="tag-dialog__heading">
        <h2 :id="titleId">{{ title }}</h2>
      </header>
      <div class="tag-dialog__body">
        <p :id="`${titleId}-description`">{{ message }}</p>
        <slot />
        <p v-if="error" class="tag-error" role="alert">{{ error }}</p>
      </div>
      <div class="tag-dialog__footer table-of-context-confirmation-dialog__actions">
        <button
          ref="cancel"
          class="button button-secondary tag-button"
          :disabled="busy"
          type="button"
          autofocus
          @click="decide(false)"
        >
          {{ cancelLabel ?? 'Cancel' }}
        </button>
        <!-- Workflow-specific checks can precede confirmation without changing other dialogs. -->
        <slot name="actions" />
        <button
          class="button button-primary tag-button tag-button--primary"
          :class="{ 'table-of-context-confirmation-dialog__danger': danger }"
          :disabled="busy || confirmDisabled"
          type="button"
          @click="decide(true)"
        >
          {{ confirmLabel }}
        </button>
      </div>
    </dialog>
  </Teleport>
</template>
<style scoped>
.table-of-context-confirmation-dialog {
  width: min(calc(100vw - var(--space-8)), var(--tag-dialog-width));
  max-height: calc(100dvh - var(--space-8));
  padding: 0;
  overflow-y: auto;
  overflow-wrap: anywhere;
  border: var(--border-width) solid var(--border-default);
  border-radius: var(--radius-card);
  background: var(--bg-surface);
  color: var(--fg-primary);
  box-shadow: var(--shadow-xs);
}
/* Long warnings and retry details scroll independently from the decision buttons. */
.table-of-context-confirmation-dialog[open] {
  display: flex;
  flex-direction: column;
  overflow-y: auto;
}
.table-of-context-confirmation-dialog .tag-dialog__body {
  /* Even an unusually long record name must leave room to read the consequences. */
  min-height: min(var(--space-10), 30dvh);
  font-size: var(--font-size-small);
  line-height: var(--line-height-body);
}
.table-of-context-confirmation-dialog .tag-dialog__body > p {
  margin: 0;
}
.table-of-context-confirmation-dialog .tag-dialog__footer button:disabled {
  cursor: not-allowed;
  opacity: var(--disabled-opacity);
}
@media (max-width: 640px) {
  .table-of-context-confirmation-dialog__actions :deep(button) {
    flex: 1 1 100%;
  }
}
.table-of-context-confirmation-dialog--wide {
  max-width: var(--editor-form-max-width);
  width: min(calc(100vw - var(--space-8)), var(--editor-form-max-width));
}
.table-of-context-confirmation-dialog .table-of-context-confirmation-dialog__danger {
  border-color: var(--action-danger-bg);
  background: var(--action-danger-bg);
  color: var(--action-text);
}
.table-of-context-confirmation-dialog
  .table-of-context-confirmation-dialog__danger:hover:not(:disabled) {
  background: var(--action-danger-bg-hover);
}
</style>
