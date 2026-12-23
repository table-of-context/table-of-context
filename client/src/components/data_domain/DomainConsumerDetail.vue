<script setup lang="ts">
import TableOfContextDetailCard from '../shared/TableOfContextDetailCard.vue';
import TableOfContextDetailFacts from '../shared/TableOfContextDetailFacts.vue';
import { experienceEnabled } from '../../services/experienceState';
import TableOfContextPage from '../shared/TableOfContextPage.vue';
import { lazyComponent } from '../shared/lazyComponent';
import EntityIcon from '../shared/EntityIcon.vue';
import { anonymousVisitor } from '../../services/accessState';
import { requestUnsavedAction } from '../../composables/useUnsavedChanges';
import type { User } from '../../services/auth';
import TableOfContextPageNavigation from '../shared/TableOfContextPageNavigation.vue';
import TableOfContextPageHeader from '../shared/TableOfContextPageHeader.vue';
import TableOfContextDetailLayout from '../shared/TableOfContextDetailLayout.vue';
import { computed, defineAsyncComponent, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { listBusinessTermsForGlossary, type BusinessTerm } from '../../services/businessTerms';
import { queryDataProducts, type DataProduct } from '../../services/dataProducts';
import { listGlossaries } from '../../services/glossaries';
import {
  getDomain,
  getDomainStewards,
  listDomains,
  type Domain,
  type DomainStewards,
} from '../../services/domains';
import DomainIconBadge from './DomainIconBadge.vue';
import DomainSubdomainsPanel from './DomainSubdomainsPanel.vue';
import AppBreadcrumb from '../shared/AppBreadcrumb.vue';
import TableOfContextIcon from '../shared/TableOfContextIcon.vue';
import EntityIconBadge from '../shared/EntityIconBadge.vue';
import DomainStewardsPanel from './DomainStewardsPanel.vue';
import UserLink from '../shared/UserLink.vue';
import TableOfContextPagination from '../shared/TableOfContextPagination.vue';

// Leaving this view cancels all remaining term catalogue pages.
let termReads = new AbortController();
onBeforeUnmount(() => termReads.abort());
const DataIssuesOverview = defineAsyncComponent(
  () => import('../data_issues/DataIssuesOverview.vue'),
);
const DomainActivityPanel = lazyComponent(() => import('./DomainActivityPanel.vue'));
const DomainQualityPanel = lazyComponent(() => import('./DomainQualityPanel.vue'));
const DomainsOverview = lazyComponent(() => import('./DomainsOverview.vue'));
const BusinessTermsOverview = lazyComponent(
  () => import('../business_term/BusinessTermsOverview.vue'),
);
const DataAssetsOverview = lazyComponent(() => import('../asset/DataAssetsOverview.vue'));

const props = defineProps<{
  domainId: number;
  currentUser?: User | null;
  routeQuery?: string;
}>();
const emit = defineEmits<{ navigate: [route: string] }>();
const domain = ref<Domain | null>(null);
const relatedDomains = ref<Domain[] | null>(null);
const hierarchyError = ref('');
const parentDomain = computed(() =>
  relatedDomains.value?.find((item) => item.id === domain.value?.parent_domain_id),
);
const childDomains = computed(() =>
  (relatedDomains.value ?? [])
    .filter((item) => item.parent_domain_id === domain.value?.id)
    .sort((first, second) => first.name.localeCompare(second.name)),
);
const assetDomainIds = computed(() => {
  // Include every readable descendant, even when the hierarchy arrives in an arbitrary order.
  const ids = new Set([props.domainId]);
  let previousSize = 0;
  while (ids.size !== previousSize) {
    previousSize = ids.size;
    for (const item of relatedDomains.value ?? []) {
      if (item.parent_domain_id != null && ids.has(item.parent_domain_id)) ids.add(item.id);
    }
  }
  return [...ids];
});
// The owning Domain remains the default scope, while the picker offers only its descendants.
const assetSubdomains = computed(() =>
  (relatedDomains.value ?? []).filter(
    (item) => item.id !== props.domainId && assetDomainIds.value.includes(item.id),
  ),
);
const stewardData = ref<DomainStewards | null>(null);
const products = ref<DataProduct[] | null>(null);
const terms = ref<BusinessTerm[] | null>(null);
const productTotal = ref(0);
const productCount = ref(0);
const productOffset = ref(0);
const productsLoading = ref(false);
const productsError = ref('');
const productPreview = ref<DataProduct[]>([]);
let productGeneration = 0;
let productTimer: ReturnType<typeof setTimeout> | undefined;
const loading = ref(true);
const error = ref('');
const stewardsLoading = ref(false);
const stewardsLoadError = ref(false);
const stewardsLoaded = ref(false);
const requestedTab = ref('overview');
const productSearch = ref('');
const subdomainsPanel = ref<HTMLElement | null>(null);
let requestId = 0;

const owner = computed(() => stewardData.value?.domain_owner ?? null);
const ownerName = computed(() => owner.value?.display_name ?? '');
const stewards = computed(() => stewardData.value?.assignments ?? null);
const tabs = computed(() => [
  { id: 'overview' as const, label: 'Overview' },
  { id: 'subdomains' as const, label: 'Sub domains' },
  ...(products.value !== null ? [{ id: 'data-products' as const, label: 'Data products' }] : []),
  { id: 'data-assets' as const, label: 'Data Assets' },
  ...(terms.value !== null ? [{ id: 'business-terms' as const, label: 'Business terms' }] : []),
  ...(stewardsLoading.value || stewardsLoaded.value
    ? [{ id: 'stewards' as const, label: 'Stewards' }]
    : []),
  ...(experienceEnabled('quality_remediation_enabled')
    ? [{ id: 'data-quality' as const, label: 'Data quality' }]
    : []),
  ...(!anonymousVisitor.value && experienceEnabled('quality_remediation_enabled')
    ? [{ id: 'data-issues' as const, label: 'Data issues' }]
    : []),
  ...(!anonymousVisitor.value ? [{ id: 'activity' as const, label: 'Activity' }] : []),
]);
// Shared URLs select only sections currently available to this Domain reader.
const activeTab = computed(
  () => tabs.value.find((tab) => tab.id === requestedTab.value)?.id ?? 'overview',
);
const stats = computed(() => [
  ...(products.value !== null
    ? [
        {
          id: 'data-products' as const,
          label: 'Data products',
          value: productCount.value,
          entityType: 'data_product' as const,
        },
      ]
    : []),
  ...(terms.value !== null
    ? [
        {
          id: 'business-terms' as const,
          label: 'Business terms',
          value: terms.value.length,
          entityType: 'business_term' as const,
        },
      ]
    : []),
  ...(stewards.value !== null
    ? [{ id: 'stewards' as const, label: 'Stewards', value: stewards.value.length, icon: 'users' }]
    : []),
]);
const overviewProducts = computed(() => productPreview.value);
const overviewTerms = computed(() =>
  [...(terms.value ?? [])]
    .sort((first, second) => first.name.localeCompare(second.name))
    .slice(0, 3),
);

function formatDate(value: string) {
  return new Intl.DateTimeFormat(undefined, { dateStyle: 'medium' }).format(new Date(value));
}

async function loadRelatedRecords(loadedDomain: Domain, currentRequest: number) {
  void loadDomainStewards(loadedDomain.id, currentRequest);
  const [loadedProducts, glossaries] = await Promise.all([
    queryDataProducts({ domainIds: [String(loadedDomain.id)], sort: 'updated', limit: 12 }).catch(
      () => null,
    ),
    listGlossaries().catch(() => null),
  ]);
  if (currentRequest !== requestId) return;

  products.value = loadedProducts?.items ?? null;
  productTotal.value = loadedProducts?.total ?? 0;
  productCount.value = productTotal.value;
  productPreview.value = loadedProducts?.items.slice(0, 3) ?? [];
  const domainGlossaries = glossaries?.filter((glossary) => glossary.domain_id === loadedDomain.id);
  if (domainGlossaries && glossaries !== null) {
    try {
      const termGroups = await Promise.all(
        domainGlossaries.map((glossary) =>
          listBusinessTermsForGlossary(glossary.id, termReads.signal),
        ),
      );
      if (currentRequest === requestId) terms.value = termGroups.flat();
    } catch {
      if (currentRequest === requestId) terms.value = null;
    }
  } else {
    terms.value = null;
  }
}

async function loadDomainStewards(domainId: number, currentRequest = requestId) {
  stewardsLoading.value = true;
  stewardsLoadError.value = false;
  try {
    const result = await getDomainStewards(domainId);
    if (currentRequest === requestId) {
      stewardData.value = result;
      stewardsLoaded.value = true;
    }
  } catch {
    if (currentRequest === requestId) {
      stewardData.value = null;
      stewardsLoadError.value = true;
      stewardsLoaded.value = true;
    }
  } finally {
    if (currentRequest === requestId) stewardsLoading.value = false;
  }
}

function updateStewardData(value: DomainStewards) {
  stewardData.value = value;
}

async function loadHierarchy(currentRequest = requestId) {
  // Show real parent and child links without changing direct-only content counts.
  relatedDomains.value = null;
  hierarchyError.value = '';
  try {
    const result = await listDomains();
    if (currentRequest === requestId) relatedDomains.value = result;
  } catch (caught) {
    if (currentRequest === requestId)
      hierarchyError.value =
        caught instanceof Error ? caught.message : 'Domain hierarchy could not be loaded.';
  }
}

async function loadDomain() {
  termReads.abort();
  termReads = new AbortController();
  const currentRequest = ++requestId;
  loading.value = true;
  error.value = '';
  domain.value = null;
  relatedDomains.value = null;
  hierarchyError.value = '';
  stewardData.value = null;
  products.value = null;
  productGeneration++;
  clearTimeout(productTimer);
  productSearch.value = '';
  productOffset.value = 0;
  productTotal.value = 0;
  productCount.value = 0;
  productPreview.value = [];
  productsError.value = '';
  productsLoading.value = false;
  terms.value = null;
  stewardsLoading.value = false;
  stewardsLoadError.value = false;
  stewardsLoaded.value = false;
  requestedTab.value = routeTab();
  try {
    const result = await getDomain(props.domainId);
    if (currentRequest === requestId) {
      domain.value = result;
      void loadHierarchy(currentRequest);
      void loadRelatedRecords(result, currentRequest);
    }
  } catch (caught) {
    if (currentRequest === requestId)
      error.value = caught instanceof Error ? caught.message : 'Unable to load domain.';
  } finally {
    if (currentRequest === requestId) loading.value = false;
  }
}
onMounted(() => {
  void loadDomain();
});
watch(() => props.domainId, loadDomain);
watch(
  () => props.routeQuery,
  () => {
    // Back and Forward restore the section without reloading the Domain's records.
    requestedTab.value = routeTab();
  },
);

function routeTab() {
  // Overview remains the default for links without a recognized, available tab.
  return new URLSearchParams(props.routeQuery ?? '').get('tab') ?? 'overview';
}

async function loadDomainProducts() {
  // Query only the selected domain and retain independent catalogue-wide domain totals.
  const current = ++productGeneration;
  const currentDomain = props.domainId;
  productsLoading.value = true;
  productsError.value = '';
  try {
    const result = await queryDataProducts({
      domainIds: [String(currentDomain)],
      search: productSearch.value,
      sort: 'updated',
      offset: productOffset.value,
      limit: 12,
    });
    if (current !== productGeneration || currentDomain !== props.domainId) return;
    products.value = result.items;
    productTotal.value = result.total;
  } catch (caught) {
    if (current === productGeneration)
      productsError.value =
        caught instanceof Error ? caught.message : 'Data products could not be loaded.';
  } finally {
    if (current === productGeneration) productsLoading.value = false;
  }
}
function changeProductPage(page: number) {
  // Continue browsing the domain without loading its complete product collection.
  productOffset.value = (page - 1) * 12;
  void loadDomainProducts();
}
watch(productSearch, () => {
  // Discard stale searches before debouncing the next bounded request.
  productGeneration++;
  clearTimeout(productTimer);
  productOffset.value = 0;
  if (products.value !== null) {
    productsLoading.value = true;
    productTimer = setTimeout(() => void loadDomainProducts(), 250);
  }
});
onBeforeUnmount(() => {
  // Leaving the domain invalidates both its background metadata and product searches.
  requestId++;
  productGeneration++;
  clearTimeout(productTimer);
});

function selectTab(tab: typeof activeTab.value) {
  const changeTab = () => {
    requestedTab.value = tab;
    // Keep unrelated URL parameters while giving each Domain section a shareable destination.
    const query = new URLSearchParams(props.routeQuery ?? '');
    if (tab === 'overview') query.delete('tab');
    else query.set('tab', tab);
    emit('navigate', `domains/${props.domainId}${query.size ? `?${query}` : ''}`);
  };
  // Leaving the embedded child editor must not silently discard unsaved domain details.
  if (subdomainsPanel.value && tab !== 'subdomains')
    void requestUnsavedAction(changeTab, subdomainsPanel.value);
  else changeTab();
}

// The page owns available sections, labels and business scope; navigation owns their controls.
const pageNavigationItems = computed(() =>
  tabs.value.map((item) => ({
    id: item.id,
    label: item.label,
    controlId: `domain-tab-${item.id}`,
    panelId: `domain-panel-${item.id}`,
    class: 'domain-detail-tab',
  })),
);
</script>

<template>
  <section class="domain-consumer-detail" :class="{ container: !domain }" :aria-busy="loading">
    <AppBreadcrumb
      v-if="!domain"
      :items="[
        { label: 'Home', href: '#discover' },
        { label: 'Domains', href: '#domains' },
        { label: 'Domain' },
      ]"
    />
    <p v-if="loading" role="status">Loading domain...</p>
    <div v-else-if="error">
      <h1 class="page-header__title">Domain unavailable</h1>
      <p role="alert">
        {{ error }}
      </p>
      <button class="button button-secondary" type="button" @click="loadDomain">Retry</button>
    </div>
    <TableOfContextPage
      v-else-if="domain"
      hero-family="domain"
      title-id="domain-detail-title"
      :breadcrumbs="[
        { label: 'Home', href: '#discover' },
        { label: 'Domains', href: '#domains' },
        { label: domain.name },
      ]"
      ><template #header
        ><TableOfContextPageHeader
          hero-family="domain"
          class="domain-detail-hero"
          embedded
          variant="banner"
          entity-emphasis="detail"
          eyebrow="Data domain"
          with-leading
          :show-brand-statement="false"
        >
          <template #leading>
            <DomainIconBadge class="entity-hero-icon" :icon="domain.icon" size="large" />
          </template>
          <template #title>
            <h1 id="domain-detail-title" class="page-header__title">{{ domain.name }}</h1>
          </template>
          <template v-if="owner" #metadata>
            <div class="domain-detail-meta page-header__status">
              <span class="domain-detail-owner">
                <span>
                  <UserLink :user-id="owner.id" :display-name="ownerName" show-avatar />
                  <small>Domain owner</small>
                </span>
              </span>
            </div>
          </template>
        </TableOfContextPageHeader></template
      >
      <template #navigation
        ><div class="domain-detail-navigation">
          <TableOfContextPageNavigation
            scope="page"
            class="domain-detail-tabs"
            aria-label="Domain sections"
            :items="pageNavigationItems"
            :active-id="activeTab"
            mode="tabs"
            @select="(id) => selectTab(id as Parameters<typeof selectTab>[0])"
          /></div
      ></template>
      <TableOfContextDetailLayout
        sidebar="compact"
        v-if="activeTab === 'overview'"
        id="domain-panel-overview"
        class="domain-detail-layout"
        role="tabpanel"
        tabindex="0"
        aria-labelledby="domain-tab-overview"
      >
        <div class="domain-detail-main">
          <section v-if="stats.length" class="domain-stats" aria-label="Domain content counts">
            <button
              v-for="stat in stats"
              :key="stat.id"
              class="domain-stat-card"
              type="button"
              @click="selectTab(stat.id)"
            >
              <span class="domain-stat-card__icon"
                ><EntityIcon
                  v-if="stat.entityType"
                  :entity-type="stat.entityType"
                  size="lg" /><TableOfContextIcon v-else :name="stat.icon"
              /></span>
              <span class="domain-stat-card__copy"
                ><strong class="domain-stat-card__value">{{ stat.value }}</strong
                ><span class="domain-stat-card__label">{{ stat.label }}</span></span
              >
              <TableOfContextIcon name="arrow" class="domain-stat-card__arrow" />
            </button>
          </section>
          <TableOfContextDetailCard title="About this domain" class="about-domain-card">
            <p class="detail-card__prose">
              {{ domain.description || 'No description has been provided for this domain yet.' }}
            </p>
          </TableOfContextDetailCard>
          <DomainSubdomainsPanel
            :domains="childDomains"
            :loading="relatedDomains === null && !hierarchyError"
            :error="hierarchyError"
            @retry="loadHierarchy()"
          />

          <section class="domain-discovery-grid" aria-label="Explore domain content">
            <TableOfContextDetailCard
              :title="products?.length ? 'Latest data products' : 'Data products'"
              class="domain-discovery-card"
            >
              <template #actions
                ><button
                  v-if="products !== null"
                  type="button"
                  class="domain-detail-link"
                  @click="selectTab('data-products')"
                >
                  View all <TableOfContextIcon name="arrow" /></button
              ></template>
              <p v-if="productsLoading" role="status">Loading data products...</p>
              <p v-else-if="productsError" role="alert">
                {{ productsError }}
                <button type="button" class="text-link" @click="loadDomainProducts">Retry</button>
              </p>
              <p v-else-if="products === null" class="domain-empty">
                Data products are unavailable right now.
              </p>
              <p v-else-if="!products.length" class="domain-empty">
                No data products are currently linked to this domain.
              </p>
              <ul
                v-if="overviewProducts.length"
                class="detail-card__list detail-card__list--divided"
              >
                <li v-for="product in overviewProducts" :key="product.id">
                  <article class="domain-discovery-item">
                    <EntityIconBadge entity-type="data_product" size="small" />
                    <span class="domain-discovery-item__copy"
                      ><strong class="detail-card__item-title">{{ product.name }}</strong
                      ><span class="detail-card__excerpt">{{ product.definition }}</span></span
                    >
                    <TableOfContextIcon name="chevron" class="domain-discovery-item__arrow" />
                  </article>
                </li>
              </ul>
            </TableOfContextDetailCard>
            <TableOfContextDetailCard title="Business terms" class="domain-discovery-card">
              <template #actions
                ><button
                  v-if="terms !== null"
                  type="button"
                  class="domain-detail-link"
                  @click="selectTab('business-terms')"
                >
                  View all <TableOfContextIcon name="arrow" /></button
              ></template>
              <p v-if="terms === null" class="domain-empty">
                Business terms are unavailable right now.
              </p>
              <p v-else-if="!terms.length" class="domain-empty">
                No business terms are currently linked to this domain.
              </p>
              <ul v-if="overviewTerms.length" class="detail-card__list detail-card__list--divided">
                <li v-for="term in overviewTerms" :key="term.id">
                  <a
                    class="domain-discovery-item detail-card__link"
                    :href="`#business-terms/${term.id}`"
                  >
                    <span class="domain-discovery-item__icon"
                      ><EntityIcon entity-type="business_term" size="lg"
                    /></span>
                    <span class="domain-discovery-item__copy"
                      ><strong class="detail-card__item-title">{{ term.name }}</strong
                      ><span class="detail-card__excerpt">{{ term.definition }}</span></span
                    >
                    <TableOfContextIcon name="chevron" class="domain-discovery-item__arrow" />
                  </a>
                </li>
              </ul>
            </TableOfContextDetailCard>
            <TableOfContextDetailCard title="Domain stewards" class="domain-discovery-card">
              <template #actions
                ><button
                  v-if="stewards !== null"
                  type="button"
                  class="domain-detail-link"
                  @click="selectTab('stewards')"
                >
                  View all <TableOfContextIcon name="arrow" /></button
              ></template>
              <p v-if="stewards === null" class="domain-empty">
                Steward information is unavailable right now.
              </p>
              <p v-else-if="!stewards.length" class="domain-empty">
                No data stewards are currently assigned to this domain.
              </p>
              <ul v-if="stewards?.length" class="detail-card__list detail-card__list--divided">
                <li v-for="assignment in stewards?.slice(0, 3) ?? []" :key="assignment.id">
                  <div class="domain-discovery-item domain-discovery-item--steward">
                    <UserLink
                      class="detail-card__link"
                      :user-id="assignment.user.id"
                      :display-name="assignment.user.display_name"
                      show-avatar
                    />
                    <TableOfContextIcon name="chevron" class="domain-discovery-item__arrow" />
                  </div>
                </li>
              </ul>
            </TableOfContextDetailCard>
          </section>
        </div>

        <aside class="domain-detail-sidebar">
          <TableOfContextDetailCard title="Domain information" class="domain-information-card">
            <TableOfContextDetailFacts layout="rows" divided>
              <div>
                <dt>Name</dt>
                <dd>{{ domain.name }}</dd>
              </div>
              <div v-if="owner">
                <dt>Domain owner</dt>
                <dd><UserLink :user-id="owner.id" :display-name="ownerName" /></dd>
              </div>
              <div v-if="parentDomain">
                <dt>Parent domain</dt>
                <dd>
                  <a :href="`#domains/${parentDomain.id}`">{{ parentDomain.name }}</a>
                </dd>
              </div>
              <div v-if="products !== null">
                <dt>Data products</dt>
                <dd>{{ productCount }}</dd>
              </div>
              <div v-if="terms !== null">
                <dt>Business terms</dt>
                <dd>{{ terms.length }}</dd>
              </div>
              <div v-if="stewards !== null">
                <dt>Stewards</dt>
                <dd>{{ stewards.length }}</dd>
              </div>
            </TableOfContextDetailFacts>
          </TableOfContextDetailCard>
          <TableOfContextDetailCard title="Related links" class="domain-related-links" as="nav">
            <ul class="detail-card__list">
              <li v-if="products !== null">
                <button class="detail-card__link" type="button" @click="selectTab('data-products')">
                  Browse data products <TableOfContextIcon name="arrow" />
                </button>
              </li>
              <li v-if="terms !== null">
                <button
                  class="detail-card__link"
                  type="button"
                  @click="selectTab('business-terms')"
                >
                  Browse business terms <TableOfContextIcon name="arrow" />
                </button>
              </li>
              <li v-if="!anonymousVisitor">
                <button class="detail-card__link" type="button" @click="selectTab('activity')">
                  View activity history <TableOfContextIcon name="arrow" />
                </button>
              </li></ul
          ></TableOfContextDetailCard>
        </aside>
      </TableOfContextDetailLayout>
      <section
        v-else-if="activeTab === 'data-products'"
        id="domain-panel-data-products"
        role="tabpanel"
        tabindex="0"
        aria-labelledby="domain-tab-data-products"
      >
        <TableOfContextDetailCard title="Data products">
          <template #description
            ><p>{{ productCount }} linked to {{ domain.name }}</p></template
          >
          <template #actions
            ><label class="domain-tab-search"
              ><TableOfContextIcon name="search" /><span class="sr-only">Search data products</span
              ><input
                v-model="productSearch"
                type="search"
                placeholder="Search data products" /></label
          ></template>
          <p v-if="productsLoading" role="status">Loading data products...</p>
          <p v-else-if="productsError" role="alert">
            {{ productsError }}
            <button type="button" class="text-link" @click="loadDomainProducts">Retry</button>
          </p>
          <p v-else-if="products === null" class="domain-empty">
            Data products are unavailable right now.
          </p>
          <p v-else-if="!products.length" class="domain-empty">
            {{
              productCount
                ? 'No matching data products found.'
                : 'No data products are currently linked to this domain.'
            }}
          </p>
          <article
            v-for="product in productsLoading || productsError ? [] : products"
            :key="product.id"
            class="domain-tab-item"
          >
            <EntityIconBadge entity-type="data_product" size="small" /><span
              ><strong>{{ product.name }}</strong
              ><small>{{ product.definition }}</small></span
            ><span class="domain-tab-date">Updated {{ formatDate(product.last_updated) }}</span>
          </article>
          <TableOfContextPagination
            v-if="products && !productsLoading && !productsError && productTotal > 0"
            :offset="productOffset"
            :count="products.length"
            :total="productTotal"
            :page-size="12"
            singular="data product"
            plural="data products"
            :loading="productsLoading"
            @page="changeProductPage"
          />
        </TableOfContextDetailCard>
      </section>
      <section
        v-else-if="activeTab === 'data-assets'"
        id="domain-panel-data-assets"
        role="tabpanel"
        tabindex="0"
        aria-labelledby="domain-tab-data-assets"
      >
        <!-- Wait for complete hierarchy context instead of briefly exposing an unscoped catalogue. -->
        <p v-if="hierarchyError" role="alert">
          {{ hierarchyError }}
          <button type="button" class="text-link" @click="loadHierarchy()">
            Retry domain hierarchy
          </button>
        </p>
        <p v-else-if="relatedDomains === null" role="status">Loading data assets...</p>
        <DataAssetsOverview
          v-else
          :key="domain.id"
          :domain-ids="assetDomainIds"
          :filter-domains="assetSubdomains"
          :move-branch="currentUser?.role === 'admin' && !anonymousVisitor ? domain : undefined"
          embedded
        />
      </section>
      <section
        v-else-if="activeTab === 'business-terms'"
        id="domain-panel-business-terms"
        role="tabpanel"
        tabindex="0"
        aria-labelledby="domain-tab-business-terms"
      >
        <BusinessTermsOverview
          :key="domain.id"
          :domain-id="domain.id"
          :current-user="currentUser ?? undefined"
          embedded
          @navigate="emit('navigate', $event)"
        />
      </section>
      <section
        v-else-if="activeTab === 'subdomains'"
        id="domain-panel-subdomains"
        ref="subdomainsPanel"
        role="tabpanel"
        tabindex="0"
        aria-labelledby="domain-tab-subdomains"
      >
        <DomainsOverview
          :key="domain.id"
          :parent-domain="domain"
          :current-user="currentUser ?? null"
          @changed="loadHierarchy()"
        />
      </section>
      <section
        v-else-if="activeTab === 'stewards'"
        id="domain-panel-stewards"
        role="tabpanel"
        tabindex="0"
        aria-labelledby="domain-tab-stewards"
      >
        <DomainStewardsPanel
          :domain-id="domain.id"
          :domain-name="domain.name"
          :data="stewardData"
          :loading="stewardsLoading"
          :load-error="stewardsLoadError"
          @update:data="updateStewardData"
          @retry="loadDomainStewards(domain.id)"
        />
      </section>
      <section
        v-else-if="activeTab === 'data-quality'"
        id="domain-panel-data-quality"
        role="tabpanel"
        tabindex="0"
        aria-labelledby="domain-tab-data-quality"
      >
        <!-- Quality evidence stays within the selected Domain's existing page shell. -->
        <DomainQualityPanel :key="domain.id" :domain-id="domain.id" :domain-name="domain.name" />
      </section>
      <section
        v-else-if="activeTab === 'data-issues'"
        id="domain-panel-data-issues"
        class="domain-issues-panel"
        role="tabpanel"
        tabindex="0"
        aria-labelledby="domain-tab-data-issues"
      >
        <!-- Issue queries and counts stay scoped to this Data Domain in the shared list. -->
        <DataIssuesOverview
          :key="domain.id"
          :domain-id="domain.id"
          :domain-name="domain.name"
          @navigate="(route) => emit('navigate', route)"
        />
      </section>
      <section
        v-else
        id="domain-panel-activity"
        role="tabpanel"
        tabindex="0"
        aria-labelledby="domain-tab-activity"
      >
        <DomainActivityPanel
          :key="domain.id"
          :domain-id="domain.id"
          :domain-name="domain.name"
          @view-domain="selectTab('overview')"
        /></section
    ></TableOfContextPage>
  </section>
</template>

<style scoped>
.domain-consumer-detail {
  padding-bottom: var(--space-9);
}

/* A visible surface and outline distinguish the owner's circular initials from the hero wash. */
.domain-detail-owner :deep(.owner-avatar--small) {
  border: var(--border-width) solid var(--border-default);
  background: var(--bg-surface);
}
.domain-detail-owner {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
}
.domain-detail-owner > span {
  display: grid;
  gap: var(--space-half);
}
.domain-detail-owner strong {
  color: var(--fg-primary);
  font-size: var(--font-size-caption);
}
.domain-detail-owner small {
  color: var(--fg-secondary);
  font-size: var(--font-size-badge);
}
.domain-detail-brand {
  flex: 0 0 auto;
  padding: var(--space-5);
}
.domain-detail-brand :deep(.table-of-context-brand-statement) {
  color: var(--hero-brand);
}

.domain-detail-layout {
  width: 100%;
}
.domain-issues-panel {
  width: 100%;
  min-width: 0;
}
.domain-detail-main {
  display: flex;
  flex-direction: column;
  gap: var(--layout-card-gap);
  min-width: 0;
  width: 100%;
}
.domain-stats {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--space-3);
  width: 100%;
}
.domain-stat-card {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  gap: var(--space-3);
  align-items: center;
  min-width: 0;
  width: 100%;
  min-height: 92px;
  padding: 14px var(--space-4);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-card);
  background: var(--bg-surface);
  color: inherit;
  text-align: left;
  transition:
    border-color var(--motion),
    background-color var(--motion);
}
.domain-stat-card:hover {
  border-color: var(--border-hover);
  background: var(--bg-subtle);
}
.domain-stat-card__icon {
  display: inline-grid;
  width: 46px;
  height: 46px;
  place-items: center;
  border-radius: 10px;
  background: var(--bg-subtle);
  color: var(--link-color);
}
.domain-stat-card__icon :deep(.icon) {
  width: 22px;
  height: 22px;
}
.domain-stat-card__copy {
  min-width: 0;
}
.domain-stat-card__value,
.domain-stat-card__label {
  display: block;
}
.domain-stat-card__value {
  color: var(--fg-primary);
  font-size: var(--font-size-section-heading);
  line-height: 1.15;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}
.domain-stat-card__label {
  margin-top: var(--space-half);
  color: var(--fg-secondary);
  font-size: var(--font-size-caption);
}
.domain-stat-card__arrow,
.domain-discovery-item__arrow {
  color: var(--link-color);
}
.domain-stat-card__arrow {
  transition: transform var(--motion);
}
.domain-stat-card:hover .domain-stat-card__arrow {
  transform: translateX(var(--card-arrow-shift));
}
.domain-discovery-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--layout-card-gap);
  width: 100%;
}
.domain-detail-link {
  align-items: center;
  gap: var(--space-1);
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--link-color);
  font-size: var(--font-size-badge);
  font-weight: 600;
  white-space: nowrap;
  /* Center the label and arrow on the first title line while keeping the full button target. */
  display: grid;
  grid-auto-flow: column;
  grid-template-rows: var(--space-5);
  align-content: start;
}
.domain-detail-link :deep(.icon),
.domain-related-links button :deep(.icon) {
  width: 14px;
  height: 14px;
}
.domain-discovery-item {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  gap: var(--space-3);
  align-items: center;
}
/* Steward identities use the same compact metadata typography as the neighboring catalogue rows. */
.domain-discovery-item--steward {
  grid-template-columns: minmax(0, 1fr) auto;
}
.domain-discovery-item__copy {
  display: block;
  min-width: 0;
}
/* Let names wrap, but keep the catalogue preview compact for long definitions. */
.domain-discovery-item__copy .detail-card__excerpt {
  display: -webkit-box;
  overflow: hidden;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}
.domain-discovery-item__icon {
  display: inline-grid;
  width: 36px;
  height: 36px;
  place-items: center;
  border-radius: var(--radius-sm);
  background: var(--bg-subtle);
  color: var(--link-color);
}
.domain-discovery-item__icon :deep(.icon) {
  width: 18px;
  height: 18px;
}
.domain-empty {
  color: var(--fg-secondary);
  font-size: var(--font-size-caption);
}
.domain-detail-sidebar {
  display: flex;
  flex-direction: column;
  gap: var(--layout-card-gap);
  min-width: 0;
  width: 100%;
}
.domain-detail-sidebar > * {
  width: 100%;
  box-sizing: border-box;
}
.domain-related-links button {
  display: flex;
  width: 100%;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-2);
  min-height: 32px;
  padding: 0;
  border: 0;
  background: transparent;
  text-align: start;
}
.domain-tab-search {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  width: min(100%, 22rem);
  min-height: var(--catalog-control-height);
  padding-inline: var(--space-3);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  color: var(--fg-secondary);
}
.domain-tab-search :deep(.icon) {
  width: var(--icon-size-small);
  height: var(--icon-size-small);
}
.domain-tab-search input {
  min-width: 0;
  width: 100%;
  border: 0;
  outline: 0;
  background: transparent;
  color: var(--fg-primary);
  font: inherit;
  font-size: var(--font-size-caption);
}
.domain-tab-item {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  gap: var(--space-3);
  align-items: center;
  min-height: 60px;
  padding-block: var(--space-2);
  border-bottom: 1px solid var(--border-subtle);
  color: inherit;
  text-decoration: none;
}
.domain-tab-item:last-child {
  border-bottom: 0;
}
.domain-tab-item > span:nth-child(2) {
  display: grid;
  min-width: 0;
  gap: 3px;
}
.domain-tab-item strong {
  color: var(--fg-primary);
  font-size: var(--font-size-small);
}
.domain-tab-item small,
.domain-tab-date {
  color: var(--fg-secondary);
  font-size: var(--font-size-caption);
}
.domain-tab-item small {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.domain-tab-date {
  white-space: nowrap;
}
.domain-tab-item__arrow {
  color: var(--link-color);
}
@media (max-width: 1200px) {
  .domain-stats {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
@media (max-width: 960px) {
  .domain-detail-sidebar {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .domain-related-links {
    grid-column: 1 / -1;
  }
  .domain-detail-brand {
    display: none;
  }
}
@media (max-width: 700px) {
  .domain-consumer-detail {
    padding-bottom: var(--space-7);
  }

  .domain-stats,
  .domain-discovery-grid,
  .domain-detail-sidebar {
    grid-template-columns: 1fr;
  }
  .domain-related-links {
    grid-column: auto;
  }
  .domain-tab-search {
    width: auto;
  }
  .domain-tab-item {
    grid-template-columns: auto minmax(0, 1fr);
  }
  .domain-tab-date {
    grid-column: 2;
  }
}
</style>
