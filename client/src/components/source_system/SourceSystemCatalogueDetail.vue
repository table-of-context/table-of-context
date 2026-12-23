<script setup lang="ts">
import TableOfContextDetailFacts from '../shared/TableOfContextDetailFacts.vue';
import TableOfContextPage from '../shared/TableOfContextPage.vue';
import { computed, onBeforeUnmount, ref, watch } from 'vue';
import { sourceSystemBreadcrumbs } from '../asset/assetBreadcrumbs';
import UserLink from '../shared/UserLink.vue';
import {
  getSourceCatalogueSystem,
  sourceTypeLabel,
  type ExplorerSource,
} from '../../services/sourceSystems';
import { getApplicationDomain, type ApplicationDomain } from '../../services/applicationDomains';

const props = defineProps<{ systemId: number }>();
const emit = defineEmits<{ navigate: [route: string] }>();
const source = ref<ExplorerSource | null>(null);
// The catalogue root uses its loaded identity without adding a fabricated parent Asset.
const physicalBreadcrumbs = computed(() => sourceSystemBreadcrumbs(source.value?.name));
const domain = ref<ApplicationDomain>();
const loading = ref(false);
const error = ref('');
let revision = 0;
async function load() {
  // Public and signed-in source reads share a catalogue route without exposing management settings.
  const current = ++revision;
  loading.value = true;
  error.value = '';
  source.value = null;
  domain.value = undefined;
  try {
    const record = await getSourceCatalogueSystem(props.systemId);
    const context =
      record.application_domain_id == null
        ? undefined
        : await getApplicationDomain(record.application_domain_id);
    if (current === revision) {
      source.value = record;
      domain.value = context;
    }
  } catch {
    if (current === revision)
      error.value = 'This source system could not be loaded. Please try again.';
  } finally {
    if (current === revision) loading.value = false;
  }
}
watch(() => props.systemId, load, { immediate: true });
onBeforeUnmount(() => {
  revision++;
});
</script>
<template>
  <TableOfContextPage
    class="source-system-catalogue-detail"
    hero-family="source-system"
    :hero-visible="!!(source && !loading && !error)"
    :breadcrumb-hierarchy="source?.source_type !== 'soda'"
    :breadcrumbs="
      source?.source_type !== 'soda'
        ? physicalBreadcrumbs
        : [
            { label: 'Home', href: '#discover' },
            { label: 'Application domains', href: '#application-domains' },
            { label: source?.name ?? 'Source system' },
          ]
    "
    title-id="source-catalogue-title"
    :title="source?.name"
    :description="source?.description ?? undefined"
  >
    <p v-if="loading" role="status">Loading source system...</p>
    <div v-else-if="error" role="alert">
      <p>{{ error }}</p>
      <button type="button" class="button button-secondary" @click="load">
        Retry loading source system
      </button>
    </div>
    <!-- The standalone page already names the source in its hero; keep its facts compact here. -->
    <section v-else-if="source" class="source-system-facts" aria-label="Source system details">
      <TableOfContextDetailFacts :columns="3">
        <div v-if="source.application_owner_id != null">
          <dt>Application owner</dt>
          <dd>
            <UserLink
              :user-id="source.application_owner_id"
              display-name="View owner"
              show-avatar
            />
          </dd>
        </div>
        <div>
          <dt>Status</dt>
          <dd>{{ source.is_active ? 'Active' : 'Inactive' }}</dd>
        </div>
        <div>
          <dt>Source type</dt>
          <dd>{{ sourceTypeLabel(source.source_type) }}</dd>
        </div>
        <div>
          <dt>Application domain</dt>
          <dd>
            <a
              v-if="domain"
              :href="`#application-domains/${domain.id}`"
              @click.prevent="emit('navigate', `application-domains/${domain.id}`)"
              >{{ domain.name }}</a
            ><span v-else>No Application Domain</span>
          </dd>
        </div>
        <div v-if="source.data_domain_id !== undefined">
          <dt>Data domain</dt>
          <dd>
            {{
              source.data_domain_name ??
              (source.data_domain_id == null
                ? 'Enterprise Shared Capability'
                : 'View source details')
            }}
          </dd>
        </div>
        <div v-if="source.asset_count !== undefined">
          <dt>Data assets</dt>
          <dd>{{ source.asset_count }}</dd>
        </div>
      </TableOfContextDetailFacts>
    </section>
  </TableOfContextPage>
</template>
<style scoped>
.source-system-catalogue-detail {
  padding-block: var(--space-5) var(--space-9);
}
.source-system-facts {
  padding: var(--detail-card-inset);
  background: var(--bg-surface);
  border: var(--border-width) solid var(--border-default);
  border-radius: var(--radius-card);
}
</style>
