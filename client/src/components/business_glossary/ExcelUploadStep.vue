<script setup lang="ts">
import { computed, ref, useId, watch } from 'vue';
import { FileSpreadsheet, Upload, X } from '@lucide/vue';
import {
  duplicateLabels,
  type DuplicatePolicy,
  type ExcelImportOptions,
} from '../../services/glossaryExcel';
import TableOfContextStatusBadge from '../shared/TableOfContextStatusBadge.vue';
// A signed Collection export can be copied only by deliberate selection.
const importAsNew = defineModel<boolean>('importAsNew', { default: false });
const duplicatePolicy = defineModel<DuplicatePolicy>('duplicatePolicy', { default: 'strict' });
const descriptions: Record<DuplicatePolicy, string> = {
  strict: 'Block the import until duplicates are resolved.',
  skip: 'Keep the existing record unchanged.',
  update: 'Review changes to the matching record before import.',
};
// A signed copy may skip a duplicate, but never overwrite an existing destination record.
watch(importAsNew, (copy) => {
  if (copy && duplicatePolicy.value === 'update') duplicatePolicy.value = 'strict';
});
const props = defineProps<{
  collectionContext?: boolean;
  file: File | null;
  options: ExcelImportOptions | null;
  busy: boolean;
  downloading: boolean;
}>();
const emit = defineEmits<{ choose: [file: File | null]; template: []; retry: [] }>();
const input = ref<HTMLInputElement | null>(null);
const dragging = ref(false);
const hintId = useId();
const maxSize = computed(() =>
  props.options
    ? `${new Intl.NumberFormat(undefined, { maximumFractionDigits: 1 }).format(props.options.max_upload_bytes / 1024 / 1024)} MiB`
    : null,
);
function changed(event: Event) {
  // Clear the native input after selection so the same corrected filename can be selected again.
  const target = event.target as HTMLInputElement;
  emit('choose', target.files?.[0] ?? null);
  target.value = '';
}
function drop(event: DragEvent) {
  // Drag/drop and the keyboard-accessible chooser share exactly the same validation path.
  dragging.value = false;
  if (!props.busy && props.options) emit('choose', event.dataTransfer?.files[0] ?? null);
}
</script>
<template>
  <section class="excel-upload" aria-label="Choose Excel workbook">
    <fieldset v-if="collectionContext" class="excel-upload__mode" :disabled="busy">
      <legend>Import mode</legend>
      <label><input v-model="importAsNew" type="radio" :value="false" /> Update existing</label>
      <label><input v-model="importAsNew" type="radio" :value="true" /> Import as new</label>
    </fieldset>
    <fieldset class="excel-upload__duplicates" :disabled="busy">
      <legend>When a new row matches an existing name</legend>
      <label v-for="(label, value) in duplicateLabels" :key="value">
        <input
          v-model="duplicatePolicy"
          type="radio"
          name="duplicate-policy"
          :value="value"
          :aria-label="label"
          :disabled="importAsNew && value === 'update'"
        />
        <span
          ><strong>{{ label }}</strong>
          <TableOfContextStatusBadge v-if="value === 'strict'" label="Default" tone="info" />
          <small>{{
            importAsNew && value === 'update'
              ? 'Unavailable when importing as new.'
              : descriptions[value]
          }}</small>
        </span>
      </label>
    </fieldset>
    <div
      class="excel-upload__drop"
      :class="{ 'excel-upload__drop--active': dragging }"
      @dragover.prevent="dragging = true"
      @dragleave.prevent="dragging = false"
      @drop.prevent="drop"
    >
      <FileSpreadsheet v-if="file" aria-hidden="true" /><Upload v-else aria-hidden="true" />
      <template v-if="file"
        ><strong>{{ file.name }}</strong
        ><button type="button" class="tag-button" :disabled="busy" @click="emit('choose', null)">
          <X aria-hidden="true" />Remove file
        </button></template
      >
      <template v-else
        ><strong>Drag your Excel workbook here</strong
        ><button
          type="button"
          class="tag-button"
          :disabled="busy || !options"
          :aria-describedby="hintId"
          @click="input?.click()"
        >
          Choose file
        </button></template
      >
      <p :id="hintId">
        .xlsx only
        <template v-if="maxSize"
          >· Maximum {{ maxSize }} · {{ options?.max_rows.toLocaleString() }} rows</template
        >
      </p>
      <input
        ref="input"
        class="sr-only"
        type="file"
        accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        tabindex="-1"
        aria-label="Excel workbook"
        :disabled="busy || !options"
        @change="changed"
      />
    </div>
    <p v-if="importAsNew">
      Use a signed Collection export. Copies get new IDs and must have unique names. Relationship
      types match by key and relationships start as drafts. Existing logical links cannot be
      reassigned.
    </p>
    <p v-else>
      Rows with an exported ID still match by ID.
      <template v-if="duplicatePolicy === 'update'"
        >Name matches keep their name, owner and status. Blank definitions and properties are
        preserved.</template
      >
      <template v-if="duplicatePolicy === 'skip' && collectionContext"
        >Links using a skipped row’s local key are also skipped.</template
      >
    </p>
    <div v-if="!importAsNew" class="excel-upload__template">
      <span>Start with the current export or an empty template.</span
      ><button
        type="button"
        class="tag-button"
        :disabled="downloading || busy || !options"
        @click="emit('template')"
      >
        {{ downloading ? 'Downloading…' : 'Download Excel template' }}
      </button>
    </div>
    <button v-if="!options && !busy" type="button" class="tag-button" @click="emit('retry')">
      Retry loading upload limits
    </button>
  </section>
</template>
<style scoped>
.excel-upload {
  display: grid;
  gap: var(--space-4);
}
.excel-upload__mode {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-4);
  padding: 0;
  margin: 0;
  border: 0;
}
.excel-upload__mode legend {
  margin-bottom: var(--space-2);
}
.excel-upload__mode label {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  cursor: pointer;
}
.excel-upload__duplicates {
  display: grid;
  min-width: 0;
  margin: 0;
  gap: var(--space-3);
  padding: var(--space-4);
  border: var(--border-width) solid var(--border-default);
  border-radius: var(--radius-card);
}
.excel-upload__duplicates legend {
  font-weight: 600;
  max-width: 100%;
}
.excel-upload__duplicates label {
  display: flex;
  gap: var(--space-3);
  align-items: flex-start;
  cursor: pointer;
}
.excel-upload__duplicates small {
  display: block;
  color: var(--fg-secondary);
  font-size: var(--font-size-small);
}
.excel-upload__duplicates strong {
  margin-right: var(--space-2);
}
.excel-upload__duplicates label:has(input:disabled) {
  cursor: default;
  color: var(--fg-secondary);
}
.excel-upload p {
  margin: 0;
  color: var(--fg-secondary);
  font-size: var(--font-size-small);
}
.excel-upload__drop {
  display: grid;
  justify-items: center;
  gap: var(--space-3);
  padding: var(--space-3) var(--space-4);
  border: var(--border-width) dashed var(--border-default);
  border-radius: var(--radius-card);
  background: var(--bg-subtle);
  text-align: center;
  overflow-wrap: anywhere;
}
.excel-upload__drop--active {
  border-color: var(--link-color);
  background: var(--status-success-bg);
}
.excel-upload__drop > svg {
  width: var(--space-7);
  height: var(--space-7);
  color: var(--link-color);
}
.excel-upload__drop button {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
}
.excel-upload__drop button svg {
  width: var(--icon-size-control);
  height: var(--icon-size-control);
}
.excel-upload__template {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: var(--space-3);
  font-size: var(--font-size-small);
  color: var(--fg-secondary);
}
</style>
