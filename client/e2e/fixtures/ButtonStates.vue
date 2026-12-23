<script setup lang="ts">
import { ref } from 'vue';
import '../../src/components/shared/catalog-actions.css';
import '../../src/styles/branding-presets.css';
import TableOfContextFilterPanel from '../../src/components/shared/TableOfContextFilterPanel.vue';
import TableOfContextPrimaryAction from '../../src/components/shared/TableOfContextPrimaryAction.vue';
import TableOfContextIconAction from '../../src/components/shared/TableOfContextIconAction.vue';
import FilterDropdown from '../../src/components/shared/FilterDropdown.vue';
import AppSelect from '../../src/components/shared/AppSelect.vue';
import PersonSelect from '../../src/components/shared/PersonSelect.vue';
import TableOfContextPagination from '../../src/components/shared/TableOfContextPagination.vue';
import TaxonomyImportDialog from '../../src/components/business_glossary/TaxonomyImportDialog.vue';

// Mount production controls so popup, keyboard and disabled states use their real rendering.
const selected = ref<string | null>(null);
const person = ref(null);
const filters = ref<string[]>([]);
const open = ref(false);
const taxonomy = ref(false);
const panelOpen = ref(false);
const offset = ref(0);
const people = async () => [{ id: 1, display_name: 'Alex Example', email: 'alex@example.test' }];
</script>
<template>
  <section class="audit-gallery" aria-label="Table of Context shared controls">
    <h1>Table of Context button states</h1>
    <div class="audit-actions">
      <button class="button">Primary</button>
      <button class="button button-secondary">Secondary</button>
      <button class="button" disabled>Disabled primary</button>
      <button class="button button-secondary" disabled>Disabled secondary</button>
      <TableOfContextPrimaryAction label="Create product" />
      <TableOfContextPrimaryAction label="Unavailable create" disabled />
      <TableOfContextIconAction name="pencil" label="Edit product" />
      <TableOfContextIconAction name="trash" label="Delete product" danger />
      <button class="icon-button" aria-label="Close">×</button>
      <button class="button button-secondary" @click="taxonomy = true">Import taxonomy</button>
    </div>
    <AppSelect
      id="audit-select"
      v-model="selected"
      label="Status"
      :options="[
        { value: 'published', label: 'Published' },
        { value: 'draft', label: 'Draft' },
      ]"
    />
    <PersonSelect id="audit-person" v-model="person" label="Owner" :search="people" />
    <FilterDropdown
      id="audit-filter"
      v-model="filters"
      v-model:open="open"
      label="Domains"
      icon="folder"
      :options="[{ value: 'customer', label: 'Customer', count: 2 }]"
    />
    <TableOfContextPagination
      :offset="offset"
      :count="5"
      :total="15"
      :page-size="5"
      singular="asset"
      plural="assets"
      :loading="false"
      @page="offset = ($event - 1) * 5"
    />
    <div class="audit-actions">
      <button class="secondary-button catalog-secondary">Retry</button>
      <button class="secondary-button catalog-secondary" disabled>Retry pending</button>
      <button class="button button-danger button-danger-filled">Confirm deletion</button>
      <button class="button button-danger button-danger-filled" disabled>Deleting</button>
    </div>
    <TableOfContextFilterPanel>
      <FilterDropdown
        id="panel-filter"
        v-model="filters"
        v-model:open="panelOpen"
        label="A very long catalogue selection that must stay inside the available space even with a very long name"
        icon="folder"
        :options="[{ value: 'customer', label: 'Customer' }]"
      />
      <AppSelect
        id="panel-select"
        label="Unavailable selection"
        :model-value="null"
        :options="[]"
        disabled
      />
    </TableOfContextFilterPanel>
    <TaxonomyImportDialog v-if="taxonomy" :glossary-id="1" @cancel="taxonomy = false" />
  </section>
</template>
<style scoped>
/* The fixture reuses Table of Context surfaces and spacing at desktop and narrow widths. */
.audit-gallery {
  width: 100%;
  max-width: var(--editor-form-max-width);
  padding: var(--space-5);
  display: grid;
  gap: var(--space-5);
  background: var(--bg-surface);
}
.audit-actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-3);
}
</style>
