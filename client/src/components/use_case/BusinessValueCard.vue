<script setup lang="ts">
import TableOfContextDetailCard from '../shared/TableOfContextDetailCard.vue';
import { useAgentAvailability } from '../../composables/useAgentAvailability';
import { nextTick, onBeforeUnmount, ref, watch } from 'vue';
import { Info, Plus, Sparkles } from '@lucide/vue';
import { listBusinessValues, type BusinessValueResponse } from '../../services/businessValues';
import { getEffectiveCapabilities } from '../../services/authorization';
import BusinessValueTable from './BusinessValueTable.vue';
import BusinessValueDialog from './BusinessValueDialog.vue';

const agentAvailable = useAgentAvailability();

const props = defineProps<{ useCaseId: number }>();
const values = ref<BusinessValueResponse[]>([]);
const loading = ref(true);
const error = ref('');
const canManage = ref(false);
const open = ref(false);
const focusAi = ref(false);
const selected = ref<BusinessValueResponse>();
let controller: AbortController | undefined;
let trigger: HTMLElement | null = null;
let requestId = 0;

async function load() {
  // Keep permissions and saved benefits aligned with the currently displayed Use Case.
  const current = ++requestId;
  controller?.abort();
  controller = new AbortController();
  values.value = [];
  canManage.value = false;
  loading.value = true;
  error.value = '';
  try {
    const [items, capability] = await Promise.all([
      listBusinessValues(props.useCaseId, controller.signal),
      getEffectiveCapabilities('use_case', { resourceId: props.useCaseId }),
    ]);
    if (current !== requestId) return;
    values.value = items;
    canManage.value = capability.edit === true;
  } catch (caught) {
    if (current === requestId)
      error.value =
        caught instanceof Error ? caught.message : 'Business benefits could not be loaded.';
  } finally {
    if (current === requestId) loading.value = false;
  }
}

function show(ai = false, value?: BusinessValueResponse, event?: Event) {
  // Open the same editor for manual entry, AI proposals or a saved benefit.
  trigger =
    event?.currentTarget instanceof HTMLElement
      ? event.currentTarget
      : (document.activeElement as HTMLElement | null);
  focusAi.value = ai;
  selected.value = value;
  open.value = true;
}
async function close() {
  // Restore the initiating control after the modal leaves the page.
  open.value = false;
  await nextTick();
  trigger?.focus();
}
watch(
  () => props.useCaseId,
  () => {
    open.value = false;
    void load();
  },
  { immediate: true },
);
onBeforeUnmount(() => {
  requestId++;
  controller?.abort();
});
</script>

<template>
  <TableOfContextDetailCard
    title="Business value"
    class="bv-card"
    title-id="business-value-card-title"
  >
    <template #icon><Sparkles /></template>
    <template #actions
      ><button
        v-if="canManage && agentAvailable"
        type="button"
        class="button button-secondary bv-card__ai"
        @click="show(true, undefined, $event)"
      >
        <Sparkles aria-hidden="true" />Propose with AI
      </button></template
    >
    <p v-if="loading" class="bv-card__state" role="status">Loading benefits…</p>
    <div v-else-if="error" class="bv-card__state">
      <p role="alert">{{ error }}</p>
      <button type="button" class="button button-secondary" @click="load">Retry benefits</button>
    </div>
    <template v-else>
      <BusinessValueTable
        v-if="values.length"
        :values="values"
        compact
        @select="show(false, $event)"
      />
      <p v-else class="bv-card__state">
        No business benefits yet.
        {{
          canManage
            ? agentAvailable
              ? 'Add a benefit or explore suggestions with AI.'
              : 'Add a benefit.'
            : 'Benefits will appear here when added.'
        }}
      </p>
    </template>
    <template v-if="!loading && !error" #footer
      ><footer class="bv-card__footer">
        <span><Info aria-hidden="true" />Estimates · Not verified</span
        ><button
          v-if="canManage"
          type="button"
          class="bv-card__add"
          @click="show(false, undefined, $event)"
        >
          <Plus aria-hidden="true" />Add value
        </button>
      </footer></template
    >
    <BusinessValueDialog
      v-if="open"
      v-model:values="values"
      :use-case-id="useCaseId"
      :can-manage="canManage"
      :focus-ai="focusAi"
      :initial-value="selected"
      @close="close"
    />
  </TableOfContextDetailCard>
</template>

<style scoped>
.bv-card__footer,
.bv-card__footer span,
.bv-card__add {
  display: flex;
  align-items: center;
  gap: var(--space-2);
}
.bv-card svg {
  width: var(--icon-size-small);
  height: var(--icon-size-small);
  flex-shrink: 0;
}
.bv-card__ai {
  min-height: var(--space-6);
  padding: var(--space-1) var(--space-2);
  font-size: var(--font-size-badge);
  border-color: var(--border-hover);
}
.bv-card__footer {
  justify-content: space-between;
  flex-wrap: wrap;

  font-size: var(--font-size-badge);
}
.bv-card__footer span {
  color: var(--fg-muted);
}
.bv-card__add {
  padding: var(--space-1) 0;
  border: 0;
  background: transparent;
  color: var(--link-color);
  font-weight: var(--font-weight-semibold);
}
.bv-card__add:hover {
  color: var(--link-hover);
  text-decoration: underline;
}
.bv-card__state {
  color: var(--fg-secondary);
  font-size: var(--font-size-small);
}
</style>
