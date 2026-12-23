<script setup lang="ts">
import { computed, ref } from 'vue';
import TableOfContextDialog from '../shared/TableOfContextDialog.vue';
import { exportMappings, reviewMappings } from '../../services/logicalMappingExcel';
import type { LogicalImportModel } from '../../services/generated/logical_import_model';
import type { MappingExcelPreview } from '../../services/generated/mapping_excel_preview';

const props = defineProps<{ models: LogicalImportModel[] }>();
defineEmits<{ close: [] }>();
// A review belongs to one target and one file. Changing either discards the approval.
const modelId = ref(props.models.length === 1 ? props.models[0].id : 0);
const file = ref<File>();
const preview = ref<MappingExcelPreview>();
const busy = ref('');
const error = ref('');
const done = ref(false);
const page = ref(0);
const pageSize = 25;
const results = ['Error', 'New', 'Updated', 'Cleared', 'Unchanged', 'Unmapped'] as const;
const summary = computed(() =>
  results.map((result) => ({
    result,
    count: preview.value?.rows.filter((row) => row.result === result).length ?? 0,
  })),
);
// Put problems and changes first so unchanged rows cannot hide a blocking issue.
const rows = computed(() =>
  [...(preview.value?.rows ?? [])].sort(
    (a, b) => results.indexOf(a.result) - results.indexOf(b.result),
  ),
);
const visible = computed(() =>
  rows.value.slice(page.value * pageSize, (page.value + 1) * pageSize),
);

function reset() {
  // Require a new preview whenever the attachment or model changes.
  preview.value = undefined;
  page.value = 0;
  error.value = '';
}
function selectFile(event: Event) {
  // Retain the original attachment through confirmation.
  reset();
  file.value = (event.target as HTMLInputElement).files?.[0];
}
async function run(action: 'Download' | 'Preview' | 'Confirm') {
  // Keep the selection stable during transfer, including when a confirmation fails.
  if (busy.value || !modelId.value) return;
  const token = preview.value?.token;
  if (action === 'Confirm' && !token) return;
  busy.value =
    action === 'Download'
      ? 'Downloading…'
      : action === 'Preview'
        ? 'Checking mappings…'
        : 'Saving mappings…';
  error.value = '';
  try {
    if (action === 'Download') await exportMappings(modelId.value);
    else if (file.value) {
      preview.value = await reviewMappings(
        modelId.value,
        file.value,
        action === 'Confirm' ? (token ?? undefined) : undefined,
      );
      page.value = 0;
      done.value = action === 'Confirm';
    }
  } catch (caught) {
    reset();
    error.value = caught instanceof Error ? caught.message : 'Could not process this workbook.';
  } finally {
    busy.value = '';
  }
}
</script>

<template>
  <TableOfContextDialog
    title="Import physical mappings"
    description="Excel · Entities and Attributes"
    :busy="!!busy"
    :wide="!!preview"
    @close="$emit('close')"
  >
    <div class="mapping-review">
      <label class="tag-field"
        >Logical Data Model
        <select v-model="modelId" :disabled="!!busy || done || models.length === 1" @change="reset">
          <option disabled :value="0">Choose a model</option>
          <option v-for="model in models" :key="model.id" :value="model.id">
            {{ model.name }} ({{ model.id }})
          </option>
        </select>
      </label>
      <template v-if="!done">
        <div class="tag-actions">
          <button
            class="tag-button"
            type="button"
            :disabled="!modelId || !!busy"
            @click="run('Download')"
          >
            Download current mappings
          </button>
        </div>
        <p class="tag-message">
          Enter the exact global_asset_name to set a mapping. Blank cells and omitted rows keep
          existing links. To remove a link, leave the name blank and enter CLEAR in the action
          column.
        </p>
        <label class="tag-field"
          >Excel workbook (.xlsx, up to 5 MB)
          <input type="file" accept=".xlsx" :disabled="!!busy || !modelId" @change="selectFile" />
        </label>
      </template>
      <p v-if="busy" role="status" class="tag-message">{{ busy }}</p>
      <p v-if="error" role="alert" class="tag-error">{{ error }}</p>
      <template v-if="preview">
        <p v-if="done" role="status" class="tag-notice">Physical mappings saved.</p>
        <p v-else-if="summary[0].count" role="alert" class="tag-error">
          Correct the errors and upload the workbook again. No changes were saved.
        </p>
        <p v-else role="status" class="tag-notice">
          {{
            preview.token
              ? 'Review the changes before confirming. This preview expires in 15 minutes.'
              : 'No mapping changes to save.'
          }}
        </p>
        <div class="tag-actions">
          <span v-for="item in summary" :key="item.result" class="tag-message"
            >{{ item.result }} <strong>{{ item.count }}</strong></span
          >
        </div>
        <div v-if="rows.length > pageSize" class="tag-pagination">
          <button class="tag-button" type="button" :disabled="!page" @click="page--">
            Previous
          </button>
          Page {{ page + 1 }} of {{ Math.ceil(rows.length / pageSize) }}
          <button
            class="tag-button"
            type="button"
            :disabled="(page + 1) * pageSize >= rows.length"
            @click="page++"
          >
            Next
          </button>
        </div>
        <ul class="mapping-review__rows" aria-label="Mapping results" tabindex="0">
          <li v-for="row in visible" :key="row.sheet + row.row">
            <strong>{{ row.result }} · {{ row.concept }}</strong> — {{ row.sheet }}, row
            {{ row.row }}
            <p v-if="row.error" class="tag-error">{{ row.error }}</p>
            <p v-if="row.current" class="tag-message">Before · {{ row.current }}</p>
            <p class="tag-message">
              {{ row.error ? 'Requested' : 'After' }} · {{ row.target ?? 'Unmapped' }}
            </p>
          </li>
        </ul>
      </template>
    </div>
    <template #footer>
      <button class="tag-button" type="button" :disabled="!!busy" @click="$emit('close')">
        {{ done ? 'Done' : 'Cancel' }}
      </button>
      <button
        v-if="!done && preview?.token"
        class="tag-button tag-button--primary"
        :disabled="!!busy"
        type="button"
        @click="run('Confirm')"
      >
        Confirm import
      </button>
      <button
        v-else-if="!done"
        class="tag-button tag-button--primary"
        :disabled="!!busy || !file || !modelId"
        type="button"
        @click="run('Preview')"
      >
        Preview mappings
      </button>
    </template>
  </TableOfContextDialog>
</template>
<style scoped>
.mapping-review {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--space-3);
}
.mapping-review__rows {
  max-height: 32dvh;
  overflow: auto;
  overflow-wrap: anywhere;
  list-style: none;
  padding: 0;
  margin: 0;
  font-size: var(--font-size-small);
}
.mapping-review__rows li {
  padding: var(--space-3) 0;
  border-top: var(--border-width) solid var(--border-subtle);
}
</style>
