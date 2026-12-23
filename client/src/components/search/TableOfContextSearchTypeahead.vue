<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import EntityIcon from '../shared/EntityIcon.vue';
import TableOfContextIcon from '../shared/TableOfContextIcon.vue';
import { entityVisual, entityVisualTokens } from '../shared/entityVisuals';
import { isCollectionSearchResult, type SearchResultItem } from '../../services/search';

const props = defineProps<{
  items: SearchResultItem[];
  activeIndex: number;
  loading: boolean;
  error: boolean;
  listId: string;
  anchor: HTMLElement | null;
}>();
const emit = defineEmits<{ choose: [item: SearchResultItem]; all: [] }>();
const availableHeight = ref(320);
const above = ref(false);
const resultsScroll = ref<HTMLDivElement | null>(null);
watch(
  () => props.activeIndex,
  async () => {
    // Keyboard selection must remain visible when a small viewport scrolls the result list.
    await nextTick();
    const container = resultsScroll.value;
    const selected = container?.querySelector('[aria-selected="true"]');
    if (!container || !selected) return;
    const bounds = container.getBoundingClientRect();
    const row = selected.getBoundingClientRect();
    if (row.top < bounds.top) container.scrollTop -= bounds.top - row.top;
    else if (row.bottom > bounds.bottom) container.scrollTop += row.bottom - bounds.bottom;
  },
);
function positionPanel() {
  // Follow the visible viewport, including the mobile keyboard, without changing page geometry.
  const rect = props.anchor?.getBoundingClientRect();
  if (!rect) return;
  const viewport = window.visualViewport;
  const top = viewport?.offsetTop ?? 0;
  const bottom = top + (viewport?.height ?? window.innerHeight);
  const below = bottom - rect.bottom;
  const before = rect.top - top;
  above.value = below < 320 && before > below;
  availableHeight.value = Math.max(0, Math.floor((above.value ? before : below) - 8));
}
watch(
  () => [props.items.length, props.loading],
  () => void nextTick(positionPanel),
);
onMounted(() => {
  // Keep the anchored disclosure inside the viewport during zoom, scrolling and keyboard resize.
  positionPanel();
  window.addEventListener('resize', positionPanel);
  window.addEventListener('scroll', positionPanel, true);
  window.visualViewport?.addEventListener('resize', positionPanel);
  window.visualViewport?.addEventListener('scroll', positionPanel);
});
onBeforeUnmount(() => {
  window.removeEventListener('resize', positionPanel);
  window.removeEventListener('scroll', positionPanel, true);
  window.visualViewport?.removeEventListener('resize', positionPanel);
  window.visualViewport?.removeEventListener('scroll', positionPanel);
});
</script>
<template>
  <div
    class="table-of-context-typeahead"
    :class="{ 'table-of-context-typeahead--above': above }"
    :style="{ maxHeight: `${availableHeight}px` }"
    role="region"
    aria-label="Search suggestions"
  >
    <div class="table-of-context-typeahead__header">
      <span>Top matches</span><small>↑ ↓ to navigate</small>
    </div>
    <span class="sr-only" role="status" aria-live="polite">{{
      loading ? 'Searching Table of Context' : error ? '' : `${items.length} suggestions available`
    }}</span>
    <div ref="resultsScroll" class="table-of-context-typeahead__scroll">
      <div v-if="loading" class="table-of-context-typeahead__state" aria-hidden="true">
        <div v-for="index in 4" :key="index" class="table-of-context-typeahead__skeleton">
          <i /><span />
        </div>
      </div>
      <p v-else-if="error" class="table-of-context-typeahead__state" role="alert">
        Suggestions couldn't be loaded.
      </p>
      <div v-else-if="!items.length" class="table-of-context-typeahead__state" role="status">
        <strong>No matching items found</strong>
        <p>Try a different search term or see all results.</p>
      </div>
      <div
        :id="listId"
        role="listbox"
        aria-label="Table of Context suggestions"
        :aria-busy="loading"
      >
        <button
          v-for="(item, index) in items"
          :id="`${listId}-${index}`"
          :key="`${item.entity_type}-${item.id}`"
          type="button"
          class="search-suggestion table-of-context-typeahead__option"
          :style="{
            '--suggestion-entity-color': isCollectionSearchResult(item)
              ? 'var(--green-700)'
              : entityVisualTokens(item.entity_type).color,
            '--suggestion-entity-background': isCollectionSearchResult(item)
              ? 'var(--green-050)'
              : entityVisualTokens(item.entity_type).background,
          }"
          role="option"
          :aria-selected="activeIndex === index"
          @mousedown.prevent
          @click="emit('choose', item)"
        >
          <span class="table-of-context-typeahead__icon"
            ><EntityIcon
              :entity-type="isCollectionSearchResult(item) ? 'business_layer' : item.entity_type"
              :asset-type="item.entity_subtype"
              size="md"
          /></span>
          <span class="table-of-context-typeahead__content"
            ><strong class="table-of-context-typeahead__title" :title="item.title">{{
              item.title
            }}</strong>
            <!-- Parent context distinguishes identically named logical concepts and Rule versions. -->
            <span
              v-if="
                item.subtitle && (item.logical_model_id || item.entity_type === 'business_rule')
              "
              class="table-of-context-typeahead__description"
              :title="item.subtitle"
              >{{ item.subtitle }}</span
            >
            <span
              v-if="item.description?.trim()"
              class="table-of-context-typeahead__description"
              :title="item.description"
              >{{ item.description }}</span
            >
          </span>
          <span
            class="table-of-context-typeahead__badge"
            :style="{
              color: isCollectionSearchResult(item) ? 'var(--suggestion-entity-color)' : undefined,
            }"
            >{{
              isCollectionSearchResult(item) ? 'Collection' : entityVisual(item.entity_type).label
            }}</span
          >
        </button>
      </div>
    </div>
    <div class="table-of-context-typeahead__footer">
      <button type="button" @click="emit('all')">
        See all results<TableOfContextIcon name="arrow" class="icon-small" /></button
      ><small>Enter ↵</small>
    </div>
  </div>
</template>
<style scoped>
.table-of-context-typeahead {
  --suggestion-label-ink: var(--neutral-800);

  position: absolute;
  z-index: var(--breadcrumb-menu-layer);
  top: calc(100% + var(--space-1));
  right: 0;
  display: flex;
  width: min(var(--typeahead-width), 78%);
  max-width: calc(100vw - var(--space-6));
  flex-direction: column;
  padding: var(--space-2) var(--space-3);
  border: var(--border-width) solid var(--workspace-control-border, var(--breadcrumb-border));
  border-radius: var(--radius-card);
  background: var(--typeahead-surface);
  color: var(--landing-hero-ink);
  box-shadow: var(--typeahead-shadow);
  backdrop-filter: blur(var(--breadcrumb-blur));
}
/* Apply the dark badge ink to this component rather than the document root. */
:global(:root[data-theme='dark'] .table-of-context-typeahead) {
  --suggestion-label-ink: var(--neutral-dark-100);
}
.table-of-context-typeahead--above {
  top: auto;
  bottom: calc(100% + var(--space-1));
}
.table-of-context-typeahead__header,
.table-of-context-typeahead__footer {
  display: flex;
  flex: 0 0 auto;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2);
  padding-inline: var(--space-3);
}
.table-of-context-typeahead__header {
  min-height: 28px;
  color: var(--neutral-700);
  font-size: var(--typeahead-small-font);
  text-transform: uppercase;
  font-weight: 700;
  letter-spacing: 0.1em;
}
.table-of-context-typeahead small {
  color: var(--neutral-700);
  font-size: var(--typeahead-small-font);
  font-weight: 400;
  text-transform: none;
  letter-spacing: normal;
}
.table-of-context-typeahead__scroll {
  min-height: 0;
  overflow-y: auto;
  overscroll-behavior: contain;
}
.table-of-context-typeahead__option {
  position: relative;
  display: flex;
  width: 100%;
  min-height: var(--typeahead-row-height);
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-2) var(--space-3);
  border: 0;
  border-radius: var(--radius-md);
  background: transparent;
  color: var(--landing-hero-ink);
  text-align: left;
}
.table-of-context-typeahead__option + .table-of-context-typeahead__option {
  border-top: var(--border-width) solid var(--neutral-100);
}
.table-of-context-typeahead__option:hover,
.table-of-context-typeahead__option[aria-selected='true'],
.table-of-context-typeahead__option:focus-visible {
  background: var(--brand-soft);
  color: var(--landing-hero-ink);
}
.table-of-context-typeahead__option:hover::before,
.table-of-context-typeahead__option[aria-selected='true']::before {
  position: absolute;
  top: var(--space-2);
  bottom: var(--space-2);
  left: 0;
  width: var(--focus-width);
  border-radius: var(--radius-sm);
  background: var(--brand-orange);
  content: '';
}
.table-of-context-typeahead__icon {
  display: grid;
  width: var(--space-7);
  height: var(--space-7);
  flex: 0 0 auto;
  place-items: center;
  border-radius: var(--radius-md);
  background: var(--suggestion-entity-background);
}
.table-of-context-typeahead__content {
  min-width: 0;
  flex: 1;
}
.table-of-context-typeahead__title,
.table-of-context-typeahead__description {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.table-of-context-typeahead__title {
  font-size: var(--font-size-caption);
  font-weight: 700;
  line-height: 1.35;
}
.table-of-context-typeahead__description {
  margin-top: var(--space-1);
  color: var(--neutral-700);
  font-size: var(--typeahead-description-font);
  line-height: 1.4;
}
.table-of-context-typeahead__badge {
  max-width: 30%;
  flex: 0 0 auto;
  padding: var(--space-1) var(--space-2);
  border-radius: var(--radius-pill);
  background: var(--suggestion-entity-background);
  color: color-mix(in srgb, var(--suggestion-entity-color) 75%, var(--suggestion-label-ink));
  font-size: var(--typeahead-small-font);
  line-height: 1.3;
  text-align: center;
  text-transform: uppercase;
  font-weight: 700;
  letter-spacing: 0.04em;
}
.table-of-context-typeahead__footer {
  min-height: var(--space-7);
  margin-top: var(--space-1);
  border-top: var(--border-width) solid var(--neutral-100);
}
.table-of-context-typeahead__footer button {
  display: flex;
  min-height: var(--space-7);
  align-items: center;
  gap: var(--space-3);
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--brand-text);
  font-size: var(--font-size-badge);
  font-weight: 700;
}
.table-of-context-typeahead button:focus-visible {
  outline: var(--focus-width) solid var(--brand-text);
  outline-offset: calc(-1 * var(--focus-width));
}
.table-of-context-typeahead__state {
  display: flex;
  min-height: calc(4 * var(--typeahead-row-height));
  flex-direction: column;
  justify-content: center;
  margin: 0;
  padding-inline: var(--space-3);
  color: var(--neutral-700);
  font-size: var(--font-size-small);
}
.table-of-context-typeahead__skeleton {
  display: flex;
  min-height: var(--typeahead-row-height);
  align-items: center;
  gap: var(--space-3);
}
.table-of-context-typeahead__skeleton i {
  width: var(--space-7);
  height: var(--space-7);
  border-radius: var(--radius-md);
  background: var(--brand-soft);
}
.table-of-context-typeahead__skeleton span {
  width: 60%;
  height: var(--space-3);
  border-radius: var(--radius-sm);
  background: var(--neutral-100);
}
@media (max-width: 1023px) {
  .table-of-context-typeahead {
    width: min(var(--typeahead-width), 100%);
  }
}
@media (max-width: 540px) {
  .table-of-context-typeahead {
    max-width: 100%;
    padding-inline: var(--space-1);
  }
  .table-of-context-typeahead__option {
    gap: var(--space-2);
    padding-inline: var(--space-2);
  }
  .table-of-context-typeahead__badge {
    max-width: 27%;
    padding-inline: var(--space-1);
  }
  .table-of-context-typeahead__header small {
    display: none;
  }
}
</style>
