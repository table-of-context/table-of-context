<script setup lang="ts">
import TableOfContextConfirmationDialog from '../shared/TableOfContextConfirmationDialog.vue';
import TableOfContextDetailCard from '../shared/TableOfContextDetailCard.vue';
import { confirmAction } from '../../composables/useActionConfirmation';
import '../shared/editor-form.css';
import '../comments/comments.css';
import { computed, ref, watch } from 'vue';
import {
  discardWorkingRevision,
  getBusinessTerm,
  publishWorkingRevision,
  type BusinessTerm,
} from '../../services/businessTerms';
import { listGlossaries } from '../../services/glossaries';
import {
  cancelRelationshipRetirement,
  listRelationshipTypes,
  relationshipTypeVersions,
  listTermRelationships,
  removeDraftRelationship,
  requestRelationshipRetirement,
  type RelationshipType,
  type TermRelationship,
} from '../../services/relationships';
import RelationshipForm from './RelationshipForm.vue';
import RelationshipTable from './RelationshipTable.vue';
import TableOfContextPageNavigation from '../shared/TableOfContextPageNavigation.vue';
import TableOfContextActionsMenu from '../shared/TableOfContextActionsMenu.vue';
import { Info, Plus } from '@lucide/vue';

const props = withDefaults(
  defineProps<{
    term: BusinessTerm;
    canEdit: boolean;
    showRevisionActions?: boolean;
    disclosure?: boolean;
    compact?: boolean;
    dense?: boolean;
  }>(),
  { showRevisionActions: true },
);
const emit = defineEmits<{
  changed: [term: BusinessTerm];
  loaded: [termId: number, rows: TermRelationship[]];
}>();

const relationships = ref<TermRelationship[]>([]);
const types = ref<RelationshipType[]>([]);
const glossaryNames = ref(new Map<number, string>());
const allowAdditionalGlossaries = ref<boolean | null>(null);
const showRetired = ref(false);
const loading = ref(true);
const loaded = ref(false);
const loadError = ref('');
const actionError = ref('');
const notice = ref('');
const busy = ref(false);
const formMode = ref<'closed' | 'create' | 'edit'>('closed');
const editing = ref<TermRelationship | null>(null);
const confirmingPublication = ref(false);

const canManage = computed(() => props.canEdit && !props.term.archived);
const activeTypes = computed(() => types.value.filter((type) => type.state === 'active'));
const outgoing = computed(() =>
  relationships.value.filter((item) => item.direction === 'outgoing'),
);
const incoming = computed(() =>
  relationships.value.filter((item) => item.direction === 'incoming'),
);
// Only the editor switches between directions. Both tabs use the same loaded relationships.
const activeDirection = ref('outgoing');
const directionTabs = computed(() => [
  {
    id: 'outgoing',
    controlId: 'term-relationships-outgoing-tab',
    panelId: 'term-relationships-outgoing',
    label: 'Outgoing relationships',
    count: outgoing.value.length,
  },
  {
    id: 'incoming',
    controlId: 'term-relationships-incoming-tab',
    panelId: 'term-relationships-incoming',
    label: 'Incoming relationships',
    count: incoming.value.length,
  },
]);
const hasPending = computed(() =>
  outgoing.value.some((item) => item.state === 'draft' || item.pending_retirement),
);
const businessLayer = computed(
  () => props.term.kind === 'business_object' || props.term.kind === 'business_attribute',
);

// Explain the scope of criticality in both relationship layouts.
const criticalityGuidance =
  'Criticality indicates that the target concept is critical in the context of the source concept. It does not make either concept globally critical or create a CDE designation.';

let loadGeneration = 0;

async function load() {
  // A slower request for a previous term or History setting must not replace the current rows.
  const generation = ++loadGeneration;
  const termId = props.term.id;
  loading.value = true;
  loadError.value = '';
  try {
    const rows = await listTermRelationships(termId, props.canEdit && showRetired.value);
    if (generation !== loadGeneration) return;
    relationships.value = rows;
    emit('loaded', termId, rows);
  } catch {
    if (generation === loadGeneration)
      loadError.value = 'Relationships could not be loaded. Please try again.';
  } finally {
    if (generation === loadGeneration) {
      loading.value = false;
      loaded.value = true;
    }
  }
}

async function loadContext() {
  const [glossaries, typeList] = await Promise.allSettled([
    listGlossaries(),
    listRelationshipTypes(props.term.glossary_id),
  ]);
  if (glossaries.status === 'fulfilled') {
    glossaryNames.value = new Map(glossaries.value.map((item) => [item.id, item.name]));
    allowAdditionalGlossaries.value =
      glossaries.value.find((item) => item.id === props.term.glossary_id)
        ?.allow_outgoing_cross_glossary_relationships ?? false;
  }
  if (typeList.status === 'fulfilled') types.value = typeList.value;
  else
    actionError.value = 'Relationship types could not be refreshed. Reload this page to try again.';
}

async function afterChange(message: string) {
  notice.value = message;
  formMode.value = 'closed';
  editing.value = null;
  await load();
  try {
    emit('changed', await getBusinessTerm(props.term.id));
  } catch {
    actionError.value =
      'The relationship was changed, but the business term could not be refreshed. Reload this page before saving further changes.';
  }
}

async function run(action: () => Promise<unknown>, message: string) {
  if (busy.value) return;
  busy.value = true;
  actionError.value = '';
  notice.value = '';
  try {
    await action();
    await afterChange(message);
  } catch (caught) {
    actionError.value = caught instanceof Error ? caught.message : 'The change could not be saved.';
  } finally {
    busy.value = false;
  }
}

function openCreate() {
  editing.value = null;
  formMode.value = 'create';
  notice.value = '';
}

function openEdit(relationship: TermRelationship, event: MouseEvent) {
  // The menu item disappears on selection. Let the dialog return focus to its row's persistent trigger.
  if (event.currentTarget instanceof HTMLElement) {
    event.currentTarget
      .closest('.actions-menu')
      ?.querySelector<HTMLButtonElement>('.actions-trigger')
      ?.focus({ preventScroll: true });
  }
  editing.value = relationship;
  formMode.value = 'edit';
  notice.value = '';
}

const onSaved = () =>
  afterChange(
    formMode.value === 'edit' ? 'Draft relationship updated.' : 'Relationship saved as a draft.',
  );

const removeDraft = (relationship: TermRelationship) =>
  run(() => removeDraftRelationship(props.term.id, relationship), 'Draft relationship removed.');

async function retire(relationship: TermRelationship) {
  const label = `${relationship.type_label} ${relationship.object_name}`;
  if (
    !(await confirmAction(
      `Retire "${label}"? It stays published until the changes are published.`,
      'Retire relationship',
    ))
  )
    return;
  return run(
    () => requestRelationshipRetirement(props.term.id, relationship),
    'Retirement requested. The relationship stays published until the changes are published.',
  );
}

const cancelRetirement = (relationship: TermRelationship) =>
  run(() => cancelRelationshipRetirement(props.term.id, relationship), 'Retirement cancelled.');

function decidePublication(accepted: boolean) {
  // The pending revision stays private until the owner explicitly confirms publication.
  confirmingPublication.value = false;
  if (accepted) void publish();
}

async function publish() {
  await run(async () => {
    const latest = await getBusinessTerm(props.term.id);
    if (!latest.working_revision_id) throw new Error('There are no pending changes to publish.');
    await publishWorkingRevision(latest, latest.working_revision_id);
  }, 'Pending changes published.');
}

async function discard() {
  if (
    !(await confirmAction(
      'Discarding removes the whole working draft, including any edits to the definition and properties. Published content is not changed. Continue?',
      'Discard draft',
    ))
  )
    return;
  await run(
    async () => discardWorkingRevision(await getBusinessTerm(props.term.id)),
    'Working draft discarded.',
  );
}

function closeForm() {
  formMode.value = 'closed';
  editing.value = null;
}

watch(
  () => props.term.id,
  () => {
    activeDirection.value = 'outgoing';
    loaded.value = false;
    void load();
    void loadContext();
  },
  { immediate: true },
);
watch(showRetired, load);
watch(() => relationshipTypeVersions.value[props.term.glossary_id], loadContext);
</script>

<template>
  <TableOfContextDetailCard
    title="Relationships"
    :as="disclosure ? 'details' : 'section'"
    :title-id="disclosure ? 'business-term-relationships-title' : 'term-relationships-title'"
    class="term-relationships"
    :class="{ 'term-relationships--compact': compact, 'term-relationships--dense': dense }"
  >
    <div v-if="canEdit" class="term-relationships__tools">
      <label class="term-relationships__toggle">
        <input v-model="showRetired" type="checkbox" />
        Show retired
      </label>
      <button
        v-if="compact && canManage && loaded && !loadError"
        class="comment-button comment-button--primary"
        type="button"
        :disabled="busy || formMode !== 'closed'"
        @click="
          activeDirection = 'outgoing';
          openCreate();
        "
      >
        <Plus class="term-relationships__icon" aria-hidden="true" /> Add relationship
      </button>
    </div>

    <p v-if="notice" class="term-relationships__notice" role="status">
      {{ notice }}
    </p>
    <p v-if="actionError" class="glossary-edit-error" role="alert">
      {{ actionError }}
    </p>

    <div v-if="canEdit && hasPending" class="term-relationships__pending" role="status">
      <p>
        Draft relationships and pending retirements are visible only to you. Readers keep seeing the
        published relationships until you publish.
        <template v-if="!showRevisionActions">
          Choose the Published status and Save changes to publish them together with your term
          edits.
        </template>
      </p>
      <div v-if="showRevisionActions" class="term-relationships__pending-actions">
        <button
          class="save-button"
          type="button"
          :disabled="busy"
          @click="confirmingPublication = true"
        >
          Publish pending changes
        </button>
        <button class="secondary-button" type="button" :disabled="busy" @click="discard">
          Discard working draft
        </button>
      </div>
    </div>

    <TableOfContextConfirmationDialog
      v-if="canManage && showRevisionActions"
      :open="confirmingPublication"
      title="Publish pending changes?"
      message="Publishing makes every pending change to this term public, including any edits to its definition and properties. Continue?"
      confirm-label="Publish changes"
      :confirm-disabled="busy"
      @decide="decidePublication"
    />

    <RelationshipForm
      v-if="formMode !== 'closed'"
      :key="editing?.id ?? 'new'"
      :subject="term"
      :types="activeTypes"
      :glossary-names="glossaryNames"
      :allow-additional-glossaries="allowAdditionalGlossaries"
      :relationship="editing"
      @saved="onSaved"
      @cancel="closeForm"
    />

    <p v-if="loading && !loaded" role="status">Loading relationships…</p>
    <p v-else-if="loadError" role="alert">
      {{ loadError }}
    </p>
    <template v-else>
      <TableOfContextPageNavigation
        v-if="compact"
        scope="section"
        mode="tabs"
        wrap
        class="term-relationships__tabs"
        aria-label="Relationship direction"
        :items="directionTabs"
        :active-id="activeDirection"
        @select="activeDirection = $event"
      />
      <div
        class="term-relationships__direction"
        v-show="!compact || activeDirection === 'outgoing'"
        :id="compact ? directionTabs[0]?.panelId : undefined"
        :role="compact ? 'tabpanel' : undefined"
        :aria-labelledby="compact ? directionTabs[0]?.controlId : undefined"
        :tabindex="compact ? 0 : undefined"
      >
        <RelationshipTable
          :rows="outgoing"
          :business-layer="businessLayer"
          :dense="dense"
          :embedded="dense || compact"
          :glossary-names="glossaryNames"
          :can-manage="canManage"
        >
          <template #header-actions>
            <button
              v-if="!compact && canManage"
              class="comment-button comment-button--primary"
              type="button"
              :disabled="busy || formMode !== 'closed'"
              @click="openCreate"
            >
              <Plus class="term-relationships__icon" aria-hidden="true" /> Add relationship
            </button>
          </template>
          <template #actions="{ row }">
            <TableOfContextActionsMenu
              v-if="row.state !== 'retired'"
              :label="`Actions for relationship to ${row.object_name}`"
              compact
              :disabled="busy"
            >
              <button
                v-if="!row.pending_retirement"
                class="action-item"
                role="menuitem"
                type="button"
                :aria-label="`${row.state === 'draft' ? 'Edit draft relationship' : 'Edit relationship'} ${row.type_label} ${row.object_name}`"
                @click="openEdit(row, $event)"
              >
                Edit relationship
              </button>
              <button
                v-if="row.state === 'draft'"
                class="action-item"
                role="menuitem"
                type="button"
                :aria-label="`Remove draft relationship ${row.type_label} ${row.object_name}`"
                @click="removeDraft(row)"
              >
                Remove draft
              </button>
              <button
                v-else-if="!row.pending_retirement"
                class="action-item"
                role="menuitem"
                type="button"
                :aria-label="`Retire relationship ${row.type_label} ${row.object_name}`"
                @click="retire(row)"
              >
                Retire relationship
              </button>
              <button
                v-else
                class="action-item"
                role="menuitem"
                type="button"
                :aria-label="`Cancel retirement of ${row.type_label} ${row.object_name}`"
                @click="cancelRetirement(row)"
              >
                Cancel pending change
              </button>
            </TableOfContextActionsMenu>
          </template>
        </RelationshipTable>
      </div>
      <div
        class="term-relationships__direction"
        v-show="!compact || activeDirection === 'incoming'"
        :id="compact ? directionTabs[1]?.panelId : undefined"
        :role="compact ? 'tabpanel' : undefined"
        :aria-labelledby="compact ? directionTabs[1]?.controlId : undefined"
        :tabindex="compact ? 0 : undefined"
      >
        <RelationshipTable
          :rows="incoming"
          incoming
          :business-layer="businessLayer"
          :dense="dense"
          :embedded="dense || compact"
          :glossary-names="glossaryNames"
          :can-manage="false"
        />
      </div>
      <details v-if="compact" class="term-relationships__criticality">
        <summary>About criticality on relationships</summary>
        <p>{{ criticalityGuidance }}</p>
      </details>
      <aside v-else class="term-relationships__info">
        <Info aria-hidden="true" />
        <div>
          <h3>About criticality on relationships</h3>
          <p>{{ criticalityGuidance }}</p>
        </div>
      </aside>
    </template>
  </TableOfContextDetailCard>
</template>

<style scoped>
/* Editor tabs and disclosure fit above and below either relationship table. */
.term-relationships--compact .term-relationships__tabs {
  gap: var(--space-2);
  margin-bottom: 0;
}
.term-relationships__tabs :deep([role='tab']) {
  padding-inline: var(--space-1);
}
.term-relationships--compact :deep(.relationship-overview__table :is(th, td)) {
  padding: var(--space-2);
}
/* Keep both directions expanded in the full-width concept overview. */
.term-relationships--dense .term-relationships__direction + .term-relationships__direction {
  padding-top: var(--space-3);
  border-top: var(--border-width) solid var(--border-subtle);
}
.term-relationships--dense .term-relationships__info {
  padding: var(--space-3);
}
.term-relationships__criticality {
  padding-block: var(--space-2);
  color: var(--fg-secondary);
  font-size: var(--font-size-small);
}
.term-relationships__criticality summary {
  color: var(--fg-primary);
  font-weight: var(--font-weight-semibold);
  cursor: pointer;
}
.term-relationships__criticality p {
  margin: var(--space-2) 0 0;
}
.term-relationships__info {
  display: flex;
  gap: var(--space-3);
  padding: var(--space-4);
  border-radius: var(--radius-md);
  background: var(--status-info-bg);
  color: var(--fg-primary);
  font-size: var(--font-size-caption);
}
.term-relationships__info h3 {
  margin: 0 0 var(--space-2);
}
.term-relationships__info > svg,
.term-relationships__icon {
  width: var(--icon-size-control);
  height: var(--icon-size-control);
  flex-shrink: 0;
}
.term-relationships__icon {
  margin-right: var(--space-1);
}
.term-relationships__tools {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-4);
}
.term-relationships__toggle {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  color: var(--fg-secondary);
  font-size: var(--font-size-small);
}
.term-relationships__notice,
.term-relationships__empty {
  margin: var(--space-3) 0 0;
  color: var(--fg-secondary);
  font-size: var(--font-size-small);
}
.term-relationships__pending {
  margin-top: var(--space-3);
  padding: var(--space-3) var(--space-4);
  border: var(--border-width) solid var(--status-warning);
  border-radius: var(--radius-md);
  background: var(--status-warning-bg);
  color: var(--fg-primary);
  font-size: var(--font-size-small);
}
.term-relationships__pending p {
  margin: 0 0 var(--space-3);
}
.term-relationships__pending-actions,
.term-relationships__actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
}
.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip-path: inset(50%);
  white-space: nowrap;
}
</style>
