<script setup lang="ts">
import '../../styles/tables.css';
import TableOfContextDetailCard from '../shared/TableOfContextDetailCard.vue';
import { computed, ref, watch } from 'vue';
import { ApiError } from '../../services/auth';
import { Database, Shield, RefreshCw, Search } from '@lucide/vue';
import TableOfContextCatalogPicker from './TableOfContextCatalogPicker.vue';
import UnityCatalogFetchDialog from './UnityCatalogFetchDialog.vue';
import type { TableOfContextCatalogRow } from '../../services/generated/table_of_context_catalog_row';
import {
  getTableOfContextCatalogOptions,
  getTableOfContextCatalogSettings,
  saveTableOfContextCatalogSettings,
} from '../../services/sourceTableOfContextCatalogs';

const props = defineProps<{ sourceId: number }>();
const rows = ref<TableOfContextCatalogRow[]>([]);
const catalogs = ref<string[]>([]);
const eligibleDomainIds = ref<number[]>([]);
const catalogsByDomain = ref<Record<string, string[]>>({});
const revision = ref('');
const filter = ref('');
const error = ref('');
const catalogError = ref('');
const message = ref('');
const refreshing = ref(false);
const loading = ref(false);
const saving = ref(false);
const original = ref('');
const number = new Intl.NumberFormat();
const fields = [
  {
    key: 'within_domain',
    label: 'Within-domain catalog',
    owner: 'Data Domain team',
  },
  {
    key: 'cross_domain',
    label: 'Cross-domain catalog',
    owner: 'Central Data Management',
  },
] as const;

// Keep hidden saved assignments intact; only domains with matching published catalog mappings are shown.
const eligibleRows = computed(() => {
  const eligible = new Set(eligibleDomainIds.value);
  return rows.value.filter((row) => eligible.has(row.domain_id));
});
const filtered = computed(() =>
  eligibleRows.value.filter((row) =>
    row.domain_name.toLocaleLowerCase().includes(filter.value.trim().toLocaleLowerCase()),
  ),
);
const pending = computed(() =>
  eligibleRows.value.reduce(
    (count, row) => count + fields.filter(({ key }) => !row[key]).length,
    0,
  ),
);
const dirty = computed(() => original.value !== JSON.stringify(rows.value));

async function refresh(sourceId = props.sourceId) {
  // Refresh provider options independently so saved assignments survive a connection failure.
  refreshing.value = true;
  catalogError.value = '';
  try {
    const options = await getTableOfContextCatalogOptions(sourceId);
    if (sourceId === props.sourceId) {
      catalogs.value = options.catalogs;
      eligibleDomainIds.value = options.eligible_domain_ids;
      catalogsByDomain.value = options.catalogs_by_domain;
    }
  } catch (failure) {
    if (sourceId === props.sourceId)
      catalogError.value =
        failure instanceof ApiError && [401, 403].includes(failure.status)
          ? failure.message
          : 'Catalogs could not be fetched from Unity Catalog. Check the source system configuration and try again.';
  } finally {
    if (sourceId === props.sourceId) refreshing.value = false;
  }
}

async function load(sourceId: number) {
  // Every registration starts from its own persisted assignment revision and catalog snapshot.
  loading.value = true;
  error.value = '';
  message.value = '';
  revision.value = '';
  catalogs.value = [];
  eligibleDomainIds.value = [];
  catalogsByDomain.value = {};
  rows.value = [];
  original.value = '';
  saving.value = false;
  void refresh(sourceId);
  try {
    const settings = await getTableOfContextCatalogSettings(sourceId);
    if (sourceId !== props.sourceId) return;
    rows.value = settings.domains;
    revision.value = settings.revision;
    original.value = JSON.stringify(rows.value);
  } catch (failure) {
    if (sourceId === props.sourceId)
      error.value = failure instanceof Error ? failure.message : 'Unable to load assignments';
  } finally {
    if (sourceId === props.sourceId) loading.value = false;
  }
}

async function save() {
  // Use the loaded revision so another administrator's newer changes are preserved.
  const sourceId = props.sourceId;
  saving.value = true;
  error.value = '';
  message.value = '';
  try {
    const settings = await saveTableOfContextCatalogSettings(sourceId, {
      revision: revision.value,
      domains: rows.value,
    });
    if (sourceId !== props.sourceId) return;
    rows.value = settings.domains;
    revision.value = settings.revision;
    original.value = JSON.stringify(rows.value);
    message.value = 'Catalog assignments saved.';
  } catch (failure) {
    if (sourceId === props.sourceId)
      error.value = failure instanceof Error ? failure.message : 'Unable to save assignments';
  } finally {
    if (sourceId === props.sourceId) saving.value = false;
  }
}

watch(
  () => props.sourceId,
  (sourceId) => void load(sourceId),
  { immediate: true },
);
</script>

<template>
  <!-- Both Unity destinations share the same fetching dialog and close it when the request settles. -->
  <UnityCatalogFetchDialog v-if="refreshing" state="loading" />
  <section class="table-of-context-catalogs" aria-labelledby="table-of-context-catalogs-heading">
    <h2 id="table-of-context-catalogs-heading">Table of Context catalogs</h2>
    <!-- Explain how these destinations deliver approved data access before administrators assign them. -->
    <aside
      class="table-of-context-catalogs__intro"
      aria-labelledby="table-of-context-catalogs-purpose"
    >
      <div class="table-of-context-catalogs__intro-layout">
        <span class="table-of-context-catalogs__icon" aria-hidden="true">
          <Database :size="40" /><Shield :size="28" />
        </span>
        <div>
          <h3 id="table-of-context-catalogs-purpose">
            Secure access for approved Use Case Activities
          </h3>
          <p>
            Choose where Table of Context deploys secure views of the data requested by teams. After
            a Data Use Contract is approved, its requested tables are exposed as views in a
            dedicated schema for the Use Case Activity.
          </p>
          <ol class="table-of-context-catalogs__steps" aria-label="Secure view deployment">
            <li>
              <strong>Request &amp; approve</strong>
              <p>Agree which tables and data access the activity needs.</p>
            </li>
            <li>
              <strong>Deploy a dedicated schema</strong>
              <p>Create a contract schema in the assigned Table of Context catalog.</p>
            </li>
            <li>
              <strong>Access secure views</strong>
              <p>Teams use views of the approved tables for their activity.</p>
            </li>
          </ol>
        </div>
      </div>
      <p>Deployment applies the contract’s approved column access, masking and row filters.</p>
    </aside>
    <p v-if="catalogError" class="table-of-context-catalogs__notice source-error" role="alert">
      {{ catalogError }}
      <button
        type="button"
        class="source-text-button"
        @click="revision ? refresh() : load(sourceId)"
      >
        Retry
      </button>
    </p>
    <TableOfContextDetailCard
      title="Catalog destinations"
      class="table-of-context-catalogs__destinations"
      v-else
      :heading-level="3"
    >
      <template #actions
        ><div class="table-of-context-catalogs__toolbar">
          <label class="table-of-context-catalogs__filter">
            <Search :size="16" aria-hidden="true" />
            <input
              v-model="filter"
              type="search"
              aria-label="Filter Data Domains"
              placeholder="Filter Data Domains"
            />
          </label>
          <small v-if="refreshing" class="table-of-context-catalogs__availability" role="status"
            >Fetching catalogs…</small
          >
          <small
            v-else-if="!catalogError"
            class="table-of-context-catalogs__availability"
            role="status"
            ><span class="table-of-context-catalogs__dot"></span
            >{{ number.format(catalogs.length) }} catalogs available</small
          >
          <button
            type="button"
            class="button button-secondary secondary-button"
            :disabled="refreshing || saving"
            @click="refresh()"
          >
            <RefreshCw :size="15" aria-hidden="true" /> Refresh catalogs
          </button>
        </div></template
      >
      <p v-if="error" class="table-of-context-catalogs__notice source-error" role="alert">
        {{ error }}
      </p>
      <button
        v-if="error && !revision && !loading"
        class="button button-secondary table-of-context-catalogs__notice"
        type="button"
        @click="load(sourceId)"
      >
        Retry loading assignments
      </button>
      <p v-if="loading" class="table-of-context-catalogs__notice" role="status">
        Loading catalog assignments…
      </p>
      <template v-else-if="revision">
        <table
          class="table-of-context-table table-of-context-table--compact table-of-context-catalogs__table"
        >
          <thead>
            <tr>
              <th scope="col">Data Domain</th>
              <th v-for="field in fields" :key="field.key" scope="col">
                {{ field.label }}<small>{{ field.owner }}</small>
              </th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in filtered" :key="row.domain_id">
              <th scope="row">{{ row.domain_name }}</th>
              <td v-for="field in fields" :key="field.key" class="table-of-context-table-control">
                <span class="table-of-context-catalogs__mobile-label">{{ field.label }}</span>
                <TableOfContextCatalogPicker
                  v-model="row[field.key]"
                  :label="`${row.domain_name} ${field.label.toLowerCase()}`"
                  :catalogs="catalogsByDomain[row.domain_id] ?? []"
                  :disabled="refreshing || saving || !!catalogError"
                />
              </td>
            </tr>
          </tbody>
        </table>
        <p
          v-if="!filtered.length && !refreshing && !catalogError"
          class="table-of-context-catalogs__notice"
        >
          {{
            eligibleRows.length
              ? 'No matching Data Domains'
              : 'No Data Domains have catalogs assigned by the published mappings.'
          }}
        </p>
        <div class="table-of-context-catalogs__footer">
          <small
            >{{ number.format(eligibleRows.length) }}
            {{ eligibleRows.length === 1 ? 'Data Domain' : 'Data Domains' }} ·
            {{ number.format(pending) }}
            {{ pending === 1 ? 'catalog assignment' : 'catalog assignments' }} pending</small
          >
          <span v-if="message" role="status">{{ message }}</span>
          <button
            type="button"
            class="button button-primary"
            :disabled="!dirty || saving || refreshing || !!catalogError"
            @click="save"
          >
            {{ saving ? 'Saving…' : 'Save assignments' }}
          </button>
        </div>
      </template>
    </TableOfContextDetailCard>
  </section>
</template>

<style scoped>
.table-of-context-catalogs {
  display: grid;
  gap: var(--space-5);
}
.table-of-context-catalogs h2,
.table-of-context-catalogs h3 {
  margin: 0;
  color: var(--fg-heading);
}
.table-of-context-catalogs h2 {
  font-size: var(--font-size-section-title);
}
.table-of-context-catalogs h3 {
  font-size: var(--font-size-card-title);
}
.table-of-context-catalogs__intro {
  padding: var(--space-4) var(--space-5);
  border: var(--border-width) solid
    color-mix(in srgb, var(--entity-data-domain-color) 35%, var(--border-default));
  border-radius: var(--radius-card);
  background: color-mix(in srgb, var(--entity-data-domain-background) 30%, var(--bg-surface));
}
.table-of-context-catalogs__intro h3 {
  font-size: var(--font-size-section-title);
}
.table-of-context-catalogs__steps strong {
  font-size: var(--font-size-body);
}
.table-of-context-catalogs__intro-layout {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  gap: var(--space-5);
  margin-bottom: var(--space-4);
}
.table-of-context-catalogs__intro p {
  margin: var(--space-1) 0 0;
  color: var(--fg-secondary);
  font-size: var(--font-size-small);
  line-height: var(--line-height-body);
}
.table-of-context-catalogs__icon {
  display: flex;
  align-items: center;
  position: relative;
  width: var(--space-10);
  height: var(--space-9);
  border-inline-end: var(--border-width) solid
    color-mix(in srgb, var(--entity-data-domain-color) 35%, var(--border-default));
  color: var(--entity-data-domain-color);
}
.table-of-context-catalogs__icon svg:last-child {
  position: absolute;
  inset-inline-start: var(--space-5);
  bottom: var(--space-2);
  background: var(--bg-surface);
}
.table-of-context-catalogs__steps {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  list-style: none;
  margin: var(--space-4) 0 0;
  padding: 0;
}
.table-of-context-catalogs__steps li {
  padding-inline: var(--space-6);
  border-inline-start: var(--border-width) solid
    color-mix(in srgb, var(--entity-data-domain-color) 35%, var(--border-default));
}
.table-of-context-catalogs__steps li:first-child {
  padding-inline-start: 0;
  border: 0;
}
.table-of-context-catalogs__steps li:last-child {
  padding-inline-end: 0;
}

.table-of-context-catalogs__toolbar,
.table-of-context-catalogs__footer {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-4);
  min-width: 0;
}
.table-of-context-catalogs__availability {
  margin-inline-start: auto;
}
.table-of-context-catalogs__toolbar button {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
}
.table-of-context-catalogs__toolbar button,
.table-of-context-catalogs__footer button {
  min-height: var(--space-7);
  padding-block: var(--space-2);
  font-size: var(--font-size-small);
}
/* Compact desktop rows keep catalog destinations easy to review together. */
.table-of-context-catalogs__table :deep(.catalog-picker__trigger) {
  min-height: var(--space-6);
  font-size: var(--font-size-small);
}
.table-of-context-catalogs small {
  color: var(--fg-muted);
}
.table-of-context-catalogs__dot {
  display: inline-block;
  margin-inline-end: var(--space-2);
  width: var(--space-2);
  height: var(--space-2);
  border-radius: 50%;
  background: var(--status-success);
}
.table-of-context-catalogs__filter {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  width: min(100%, 282px);
  min-height: var(--space-7);
  padding: 0 var(--space-3);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  color: var(--fg-muted);
}
.table-of-context-catalogs__filter:focus-within {
  outline: 2px solid var(--focus-ring);
}
.table-of-context-catalogs__filter input {
  width: 100%;
  min-width: 0;
  border: 0;
  outline: 0;
  background: transparent;
  color: var(--fg-primary);
}
.table-of-context-catalogs__table {
  table-layout: fixed;
}
.table-of-context-catalogs__table th:first-child {
  width: 25%;
}
.table-of-context-catalogs__table th small {
  display: block;
  margin-top: var(--space-1);
  font-weight: normal;
}
.table-of-context-catalogs__footer {
  padding-top: var(--detail-card-gap);
  border-top: 1px solid var(--border-default);
}
.table-of-context-catalogs__footer button {
  margin-inline-start: auto;
}
.table-of-context-catalogs__notice {
  margin: 0;
}

.table-of-context-catalogs__mobile-label {
  display: none;
}
@media (width <= 48rem) {
  .table-of-context-catalogs__intro-layout {
    grid-template-columns: 1fr;
  }
  .table-of-context-catalogs__icon {
    border: 0;
  }
  .table-of-context-catalogs__steps {
    grid-template-columns: 1fr;
    gap: var(--space-4);
  }
  .table-of-context-catalogs__steps li {
    border: 0;
    padding: 0;
  }
}
@media (width <= 660px) {
  .table-of-context-catalogs__availability {
    margin-inline-start: 0;
  }
  .table-of-context-catalogs__table :deep(.catalog-picker__trigger) {
    min-height: var(--form-select-height);
  }
  .table-of-context-catalogs__table,
  .table-of-context-catalogs__table tbody,
  .table-of-context-catalogs__table tr,
  .table-of-context-catalogs__table td,
  .table-of-context-catalogs__table tbody th:first-child {
    display: block;
    width: 100%;
  }
  .table-of-context-catalogs__table thead {
    display: none;
  }
  .table-of-context-catalogs__table td {
    border: 0;
    padding-inline: var(--space-5);
  }
  .table-of-context-catalogs__mobile-label {
    display: block;
    margin-bottom: var(--space-1);
    color: var(--fg-muted);
  }
}
</style>
