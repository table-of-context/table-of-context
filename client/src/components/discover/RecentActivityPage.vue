<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue';
import { usePersistentViewState } from '../../composables/usePersistentViewState';
import AppSelect from '../shared/AppSelect.vue';
import TableOfContextPage from '../shared/TableOfContextPage.vue';
import ActivityDiscoveryCard from './ActivityDiscoveryCard.vue';
import ActivityFeed from './ActivityFeed.vue';
import ActivitySidebar from './ActivitySidebar.vue';
import ActivitySummaryCard from './ActivitySummaryCard.vue';
import {
  listTableOfContextActivityFeed,
  type TableOfContextActivityFeedFilters,
  type TableOfContextActivityFeedItem,
} from '../../services/tableOfContextActivities';

type ActivityEventType = TableOfContextActivityFeedItem['event_type'];

const emit = defineEmits<{
  navigate: [route: string];
  support: [];
}>();

const dateRanges = [
  { value: '7', label: 'Last 7 days' },
  { value: '30', label: 'Last 30 days' },
  { value: '90', label: 'Last 90 days' },
  { value: 'all', label: 'All time' },
];
const stats = [
  { key: 'views', label: 'Items viewed', icon: 'eye', tone: 'viewed' },
  { key: 'opens', label: 'Items opened', icon: 'document', tone: 'opened' },
  { key: 'favorites', label: 'Added to favorites', icon: 'bookmark', tone: 'favorites' },
  { key: 'search_clicks', label: 'Search selections', icon: 'search', tone: 'searches' },
] as const;
const breadcrumbItems = [{ label: 'Home', href: '#discover' }, { label: 'Recent activity' }];

const search = ref('');
const activityType = ref<'all' | ActivityEventType>('all');
const dateRange = ref('30');
const page = ref(0);
// Restore the activity browsing context before filter changes can reset the selected page.
usePersistentViewState(
  'activity',
  { q: search, type: activityType, days: dateRange, page },
  {
    type: { values: ['all', 'view', 'open', 'favorite', 'search_click', 'update', 'delete'] },
    days: { values: dateRanges.map((range) => range.value) },
    page: { minimum: 0 },
  },
);
const feed = ref<Awaited<ReturnType<typeof listTableOfContextActivityFeed>> | null>(null);
const loading = ref(true);
const error = ref('');
const pageSize = 20;
const totalPages = computed(() => Math.ceil((feed.value?.total ?? 0) / pageSize));
const firstVisibleItem = computed(() => page.value * pageSize + 1);
const lastVisibleItem = computed(() =>
  Math.min((page.value + 1) * pageSize, feed.value?.total ?? 0),
);
const hasSearchOrTypeFilter = computed(
  () => Boolean(search.value.trim()) || activityType.value !== 'all',
);
const selectedDays = computed(() => (dateRange.value === 'all' ? null : Number(dateRange.value)));

let loadTimer: ReturnType<typeof setTimeout> | undefined;
let activeRequest: AbortController | undefined;

async function loadActivities() {
  const controller = new AbortController();
  activeRequest?.abort();
  activeRequest = controller;
  loading.value = true;
  error.value = '';

  const filters: TableOfContextActivityFeedFilters = {
    offset: page.value * pageSize,
    limit: pageSize,
    days: selectedDays.value,
    eventType: activityType.value === 'all' ? null : activityType.value,
    search: search.value.trim(),
  };

  try {
    feed.value = await listTableOfContextActivityFeed(filters, controller.signal);
  } catch (caught) {
    if (!controller.signal.aborted) {
      error.value =
        caught instanceof Error ? caught.message : 'Recent activity could not be loaded.';
    }
  } finally {
    if (!controller.signal.aborted) loading.value = false;
  }
}

function scheduleLoad() {
  window.clearTimeout(loadTimer);
  loadTimer = window.setTimeout(() => void loadActivities(), search.value.trim() ? 250 : 0);
}

function clearFilters() {
  search.value = '';
  activityType.value = 'all';
  dateRange.value = '30';
  page.value = 0;
}

watch([search, activityType, dateRange], () => {
  page.value = 0;
  scheduleLoad();
});
watch(page, scheduleLoad);
onMounted(scheduleLoad);
onUnmounted(() => {
  window.clearTimeout(loadTimer);
  activeRequest?.abort();
});
</script>

<template>
  <TableOfContextPage
    class="activity-page"
    title="Recent activity"
    title-id="activity-page-title"
    description="Your latest actions and updates across Table of Context."
    :breadcrumbs="breadcrumbItems"
    action-scope="page"
  >
    <template #actions>
      <AppSelect
        id="activity-date-range"
        v-model="dateRange"
        class="activity-date-select"
        label="Date range"
        :options="dateRanges"
        label-hidden
        size="compact"
      />
    </template>
    <div class="activity-page__inner">
      <section class="activity-overview-grid" aria-label="Activity overview">
        <div class="activity-summary-grid" :aria-busy="loading && !feed">
          <ActivitySummaryCard
            v-for="stat in stats"
            :key="stat.key"
            :icon="stat.icon"
            :label="stat.label"
            :tone="stat.tone"
            :value="feed?.summary[stat.key] ?? null"
            :loading="loading"
          />
        </div>
        <ActivityDiscoveryCard @navigate="emit('navigate', $event)" />
      </section>

      <div class="activity-content-grid">
        <ActivityFeed
          :items="feed?.items ?? []"
          :total="feed?.total ?? 0"
          :loading="loading"
          :error="error"
          :search="search"
          :activity-type="activityType"
          :page="page"
          :page-size="pageSize"
          :total-pages="totalPages"
          :first-item="firstVisibleItem"
          :last-item="lastVisibleItem"
          :has-filters="hasSearchOrTypeFilter"
          @update:search="search = $event"
          @update:activity-type="activityType = $event"
          @update:page="page = $event"
          @retry="scheduleLoad"
          @clear-filters="clearFilters"
          @navigate="emit('navigate', $event)"
        />
        <ActivitySidebar @navigate="emit('navigate', $event)" @support="emit('support')" />
      </div>
    </div>
  </TableOfContextPage>
</template>

<style scoped>
.activity-page__inner {
  display: grid;
  gap: var(--space-5);
}

.activity-date-select {
  width: min(100%, 12rem);
}

.activity-overview-grid,
.activity-content-grid {
  display: grid;
  grid-template-columns: minmax(0, 3fr) minmax(260px, 1fr);
  gap: var(--space-4);
  align-items: start;
}

.activity-summary-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: var(--space-3);
}

@media (max-width: 1180px) {
  .activity-overview-grid,
  .activity-content-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 900px) {
  .activity-summary-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 640px) {
  .activity-page__inner {
    gap: var(--space-4);
  }

  .activity-date-select {
    width: 100%;
  }

  .activity-summary-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
