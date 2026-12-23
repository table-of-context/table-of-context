<script setup lang="ts">
import TableOfContextTableSurface from '../shared/TableOfContextTableSurface.vue';
import TableOfContextDetailCard from '../shared/TableOfContextDetailCard.vue';
import { onBeforeUnmount, ref, watch } from 'vue';
import { getReleaseSummaries } from '../../services/dataProductPublications';
import type { PublicationReleaseSummary } from '../../services/generated/publication_release_summary';
import { publicationChannel, releaseDate } from './publicationPresentation';
import PublicationActor from './PublicationActor.vue';

const props = defineProps<{ productId: number; currentVersion?: string | null }>();
defineEmits<{ viewContract: [version: string] }>();
const items = ref<PublicationReleaseSummary[]>([]);
const offset = ref(0);
const total = ref(0);
const loading = ref(false);
const error = ref('');
const pageSize = 20;
let generation = 0;
async function load() {
  const current = ++generation;
  loading.value = true;
  error.value = '';
  items.value = [];
  try {
    const page = await getReleaseSummaries(props.productId, offset.value, pageSize);
    if (current === generation) {
      items.value = page.items;
      total.value = page.total;
    }
  } catch {
    if (current === generation) error.value = 'Release history could not be loaded. Please retry.';
  } finally {
    if (current === generation) loading.value = false;
  }
}
watch(
  () => props.productId,
  () => {
    offset.value = 0;
    void load();
  },
  { immediate: true },
);
watch(offset, load);
onBeforeUnmount(() => {
  ++generation;
});
</script>

<template>
  <TableOfContextDetailCard title="Releases" class="product-release-history" :aria-busy="loading">
    <p>Published releases are immutable and belong to this major-version entry only.</p>
    <p v-if="loading" role="status">Loading published releases…</p>
    <p v-else-if="error" role="alert">
      {{ error }} <button type="button" class="text-link" @click="load">Retry releases</button>
    </p>
    <p v-else-if="!total">
      No managed releases have been published. A proposal or legacy baseline is not a published
      release.
    </p>
    <TableOfContextTableSurface
      v-else
      class="product-release-scroll"
      label="Published releases"
      compact
      embedded
    >
      <caption class="sr-only">
        Immutable published releases for this Data Product
      </caption>
      <thead>
        <tr>
          <th scope="col">Version</th>
          <th scope="col">Published</th>
          <th scope="col">Publisher / channel</th>
          <th scope="col">Changes</th>
          <th scope="col">Compatibility</th>
          <th scope="col">Declaration</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="release in items" :key="release.id">
          <td>
            <strong>v{{ release.version }}</strong
            ><small v-if="release.version === currentVersion">Current</small
            ><small v-else>Historical</small>
          </td>
          <td>{{ releaseDate(release.published_at) }}</td>
          <td>
            <PublicationActor
              :display-name="release.publisher?.name"
              :user-id="release.publisher?.kind === 'user' ? release.publisher.id : null"
            /><small>{{ publicationChannel(release.channel) }}</small>
          </td>
          <td>
            <ul v-if="release.change_summary?.length">
              <li v-for="(change, index) in release.change_summary" :key="index">{{ change }}</li>
            </ul>
            <span v-else>No change summary recorded</span>
          </td>
          <td>
            {{
              release.compatibility === 'initial'
                ? 'Initial release'
                : release.compatibility === 'new_major'
                  ? 'New major release'
                  : release.compatibility === 'passed'
                    ? 'Recorded compatible'
                    : release.compatibility === 'failed'
                      ? 'Recorded incompatible'
                      : 'Compatibility unproven'
            }}
          </td>
          <td>
            <button
              type="button"
              class="button button-secondary"
              @click="$emit('viewContract', release.version)"
            >
              View YAML
            </button>
          </td>
        </tr>
      </tbody>
    </TableOfContextTableSurface>
    <nav v-if="total > pageSize" aria-label="Release history pages">
      <button
        type="button"
        class="button button-secondary"
        :disabled="loading || offset === 0"
        @click="offset -= pageSize"
      >
        Previous
      </button>
      <span>{{ offset + 1 }}–{{ Math.min(offset + pageSize, total) }} of {{ total }}</span>
      <button
        type="button"
        class="button button-secondary"
        :disabled="loading || offset + pageSize >= total"
        @click="offset += pageSize"
      >
        Next
      </button>
    </nav>
  </TableOfContextDetailCard>
</template>

<style scoped>
.product-release-history p {
  color: var(--fg-secondary);
}
.product-release-scroll :deep(table) {
  min-width: 48rem;
}
.product-release-history td {
  color: var(--fg-primary);
}
.product-release-history small {
  display: block;
  margin-top: var(--space-1);
  color: var(--fg-secondary);
}
.product-release-history ul {
  padding-left: var(--space-4);
  margin: 0;
}
.product-release-history nav {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: end;
  gap: var(--space-3);
  color: var(--fg-secondary);
}
</style>
