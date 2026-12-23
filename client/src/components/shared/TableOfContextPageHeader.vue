<script setup lang="ts">
import EntityHero from './EntityHero.vue';
import EntityIcon from './EntityIcon.vue';
import type { HeroFamily, HeroSize, HeroVariant } from './heroFamilies';
import TableOfContextBrandStatement from './TableOfContextBrandStatement.vue';
import { computed } from 'vue';
import { entityVisualTokens, externalEntityType, type EntityIdentity } from './entityVisuals';

const props = withDefaults(
  defineProps<{
    heroFamily?: HeroFamily;
    entityType?: EntityIdentity;
    entityAccent?: boolean;
    entityEmphasis?: 'overview' | 'detail';
    heroSize?: HeroSize;
    heroVariant?: HeroVariant;
    embedded?: boolean;
    eyebrow?: string;
    title?: string;
    description?: string;
    titleId?: string;
    actionScope?: 'page' | 'entity' | 'tab' | 'collection' | 'section';
    variant?: 'compact' | 'entity' | 'banner' | 'technical';
    surface?: 'plain' | 'card' | 'photo';
    withLeading?: boolean;
    glossaryHero?: boolean;
    brandMessage?: string;
    backgroundImage?: string;
    showBrandStatement?: boolean;
  }>(),
  { variant: 'compact', surface: 'plain', actionScope: 'entity', entityAccent: true },
);
// Compact workflow headers can share the entity accent without adopting a different hero layout.
const legacyAccent = computed(() =>
  props.entityAccent && !props.heroFamily && props.entityType
    ? { '--entity-accent-color': entityVisualTokens(props.entityType).color }
    : {},
);
// Technical and scoped-result details opt in explicitly without changing their structural variant.
const emphasis = computed(
  () => props.entityEmphasis ?? (props.variant === 'entity' ? 'detail' : 'overview'),
);
// Cross-catalogue pages use the same embedded title scale without borrowing an entity icon.
const framed = computed(() => !!props.heroFamily || props.embedded);
const detailHeader = computed(() => framed.value && emphasis.value === 'detail');
const showBrand = computed(() => !detailHeader.value && props.showBrandStatement !== false);
</script>

<template>
  <component
    :is="framed ? EntityHero : 'header'"
    v-bind="
      framed
        ? {
            family: heroFamily,
            size:
              heroSize ?? (variant === 'compact' || variant === 'banner' ? 'compact' : 'standard'),
            variant: heroVariant,
            image: backgroundImage,
            embedded,
            emphasis,
          }
        : {}
    "
    class="table-of-context-page-header page-header domains-hero"
    :style="{
      ...legacyAccent,
      ...(backgroundImage && !detailHeader
        ? { '--upper-hero-image': `url(${backgroundImage})` }
        : {}),
    }"
    :data-entity-theme="
      heroFamily || entityType ? externalEntityType(heroFamily ?? entityType) : undefined
    "
    :data-entity-emphasis="framed || entityType ? emphasis : undefined"
    :data-header-variant="variant"
    :data-header-surface="detailHeader ? 'card' : glossaryHero ? 'photo' : surface"
    :class="{
      'entity-color-surface': entityAccent && !heroFamily && !!entityType,
      'domains-hero--with-leading':
        withLeading || !!$slots.leading || (!!heroFamily && !$slots.identity),
      'domains-hero--with-brand': !detailHeader && (!!$slots.brand || showBrand),
      'domains-hero--identity-only':
        !!$slots.identity && !$slots.action && (detailHeader || (!$slots.brand && !showBrand)),
      'domains-hero--glossary': !heroFamily && (glossaryHero || surface === 'photo'),
    }"
  >
    <slot name="breadcrumbs" />
    <slot name="identity">
      <div
        v-if="withLeading || $slots.leading || heroFamily"
        class="table-of-context-page-header__leading"
      >
        <slot name="leading"
          ><EntityIcon
            v-if="heroFamily"
            :entity-type="heroFamily"
            size="xl"
            variant="soft"
            class="entity-hero-icon"
        /></slot>
      </div>
      <div class="domains-hero__copy">
        <slot name="eyebrow"
          ><p v-if="eyebrow" class="domains-hero__eyebrow page-header__eyebrow">
            {{ eyebrow }}
          </p></slot
        >
        <slot name="title"
          ><h1 :id="titleId" class="page-header__title">{{ title }}</h1></slot
        >
        <slot name="description"
          ><p v-if="description" class="domains-hero__description page-header__description">
            {{ description }}
          </p></slot
        >
        <slot name="status" />
        <slot name="metadata" />
      </div>
    </slot>
    <div
      v-if="$slots.action || (!detailHeader && $slots.brand) || showBrand"
      class="domains-hero__actions"
    >
      <slot v-if="!detailHeader" name="brand"
        ><TableOfContextBrandStatement
          v-if="showBrand"
          :message="brandMessage"
          :size="variant === 'banner' ? 'detail' : 'compact'"
      /></slot>
      <div
        v-if="$slots.action"
        class="table-of-context-page-header__action-group"
        :data-action-scope="actionScope"
      >
        <slot name="action" />
      </div>
      <slot name="supporting" />
    </div>
  </component>
</template>

<style scoped>
.domains-hero {
  position: relative;
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: center;
  gap: var(--layout-section-gap);
  margin-bottom: var(--layout-section-gap);
  isolation: isolate;
  min-height: var(--upper-compact-min-height);
  width: 100%;
}
/* Keep open header menus above positioned content in the following section. */
.domains-hero:has(.domains-hero__actions [aria-haspopup='menu'][aria-expanded='true']) {
  z-index: 1;
}
/* Legacy workflow geometry stays intact; only its existing header receives the decorative wash. */
.table-of-context-page-header.entity-color-surface:not(.entity-hero) {
  background-image: var(--entity-accent-gradient);
}

.domains-hero--identity-only {
  grid-template-columns: minmax(0, 1fr);
}
.domains-hero--with-leading {
  grid-template-columns: auto minmax(0, 1fr) auto;
}
/* Let the copy use the remaining width when the visitor has no available actions. */
.domains-hero--with-leading:not(:has(.domains-hero__actions)) {
  grid-template-columns: auto minmax(0, 1fr);
}
.domains-hero:not(.domains-hero--with-leading):not(:has(.domains-hero__actions)) {
  grid-template-columns: minmax(0, 1fr);
}
/* Brand statements and optional actions share the browse header's final grid track. */
.table-of-context-page-header[data-header-variant='banner'].domains-hero--with-leading.domains-hero--with-brand {
  grid-template-columns: auto minmax(0, 1fr) minmax(max-content, 1fr);
}

.domains-hero__copy,
.domains-hero__actions,
.table-of-context-page-header__leading {
  position: relative;
  min-width: 0;
}
.domains-hero__copy {
  overflow-wrap: anywhere;
}
/* Titles start level with the identity icon on every landing page, regardless of description length. */
.domains-hero--with-leading .domains-hero__copy {
  align-self: start;
}
.table-of-context-page-header__action-group {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: var(--space-3);
}
.table-of-context-page-header:not(.entity-hero)[data-header-surface='card'] {
  padding: var(--space-4);
  border: var(--border-width) solid var(--border-default);
  border-radius: var(--radius-card);
  background-color: var(--bg-surface);
}
.table-of-context-page-header[data-header-variant='banner'] {
  padding-block: var(--space-2);
}
.table-of-context-page-header[data-header-variant='banner'] .domains-hero__actions {
  /* Browse actions share a row with branding so repeat visitors reach results sooner. */
  max-width: none;
  flex-direction: row;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: var(--space-5);
}
.table-of-context-page-header[data-header-variant='banner'].domains-hero--with-brand
  .domains-hero__actions {
  justify-content: space-between;
}
.table-of-context-page-header[data-header-variant='entity'] {
  padding-block: var(--space-5);
}
/* Framed identity cards use the same breathing room as their supporting cards. */
.table-of-context-page-header[data-header-variant='entity'][data-header-surface='card'] {
  padding-block: var(--space-4);
}
.table-of-context-page-header[data-header-variant='technical'] {
  padding-block: var(--space-4);
}
.table-of-context-page-header__leading {
  align-self: start;
}
/* Browse and detail identity icons share definition without recoloring metadata or dark mode. */
:global(
  :root:not([data-theme='dark'])
    .table-of-context-page-header[data-header-variant='banner'][data-entity-theme]
    .table-of-context-page-header__leading
),
:global(
  :root:not([data-theme='dark'])
    .table-of-context-page-header[data-entity-emphasis='detail'][data-entity-theme]
    .entity-hero-icon
) {
  --entity-icon-background-override: color-mix(
    in srgb,
    var(--entity-accent-color) 15%,
    var(--bg-surface)
  );
}

.domains-hero__eyebrow {
  margin: 0 0 var(--space-1);
  color: var(--fg-secondary);
  font-weight: 500;
}
.domains-hero h1 {
  margin: 0;
  color: var(--fg-heading);
}
.domains-hero__description {
  max-width: 46rem;
  margin: var(--space-2) 0 0;
  color: var(--fg-secondary);
}
/* Short lifecycle labels sit beside the name when both fit on one line. */
.domains-hero__copy :deep(.page-header__title-row) {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-1) var(--space-3);
}
.domains-hero__copy :deep(.page-header__title-row h1) {
  min-width: 0;
}
/* Keep saved status below the complete description, including wrapped lines. */
.domains-hero__copy :deep(.page-header__status) {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2);
  margin-top: var(--space-3);
}
.domains-hero__copy :deep(.page-header__status .table-of-context-status-badge) {
  max-width: 100%;
  white-space: normal;
  overflow-wrap: anywhere;
}
.domains-hero__actions {
  display: flex;
  min-width: 0;
  max-width: 32rem;
  flex-direction: column;
  align-items: flex-end;
  gap: var(--space-3);
}
.domains-hero--glossary {
  min-height: var(--upper-photo-min-height);
  padding: var(--space-6);
  border: var(--border-width) solid var(--hero-border);
  border-radius: var(--radius-card);
  background:
    var(--hero-overlay),
    var(--upper-hero-image, url('../../assets/hero-glossary-calm.svg')) center right / cover;
}
.domains-hero--glossary::before {
  content: none;
}
.domains-hero--glossary .domains-hero__eyebrow,
.domains-hero--glossary h1 {
  color: var(--hero-heading);
}
.domains-hero--glossary .domains-hero__description {
  color: var(--hero-text);
}
.domains-hero--glossary .domains-hero__actions :deep(.table-of-context-brand-statement) {
  color: var(--hero-brand);
}
@media (max-width: 1023px) {
  .domains-hero:not(.domains-hero--with-leading) .domains-hero__actions {
    grid-column: 1 / -1;
  }
  /* Identity marks must not squeeze tablet titles between the icon and page actions. */
  .domains-hero--with-leading {
    grid-template-columns: auto minmax(0, 1fr);
  }
  .table-of-context-page-header[data-header-variant='banner'].domains-hero--with-leading.domains-hero--with-brand {
    grid-template-columns: auto minmax(0, 1fr);
  }
  .domains-hero--with-leading .domains-hero__actions {
    grid-column: 1 / -1;
  }
  .domains-hero__actions {
    justify-content: end;
  }
}

@media (max-width: 720px) {
  .domains-hero {
    grid-template-columns: minmax(0, 1fr);
    gap: var(--space-4);
  }
  .domains-hero--with-leading {
    grid-template-columns: auto minmax(0, 1fr);
  }
  .domains-hero--with-leading .domains-hero__actions {
    grid-column: 1 / -1;
  }
  .domains-hero__actions {
    min-width: 0;
    align-items: stretch;
  }
  .table-of-context-page-header__action-group {
    justify-content: flex-start;
  }
  .domains-hero__actions :slotted(.create-button) {
    width: 100%;
  }
  .domains-hero--glossary {
    min-height: 0;
    padding: var(--space-4);
    background:
      var(--hero-overlay-mobile),
      var(--upper-hero-image, url('../../assets/hero-glossary-calm.svg')) center right / cover;
  }
}
/* EntityHero owns surface geometry; legacy workflows retain their existing compact header. */
.table-of-context-page-header.entity-hero {
  min-height: var(--entity-hero-neutral-height);
  padding: var(--entity-hero-padding);
  border-color: var(--hero-border);
}
.table-of-context-page-header.entity-hero[data-hero-variant='photographic'] {
  min-height: var(--entity-hero-photo-height);
}
.table-of-context-page-header.entity-hero[data-hero-variant='graphical'] {
  min-height: var(--entity-hero-graphic-height);
}
.table-of-context-page-header.entity-hero[data-hero-size='compact'] {
  min-height: var(--entity-hero-compact-height);
}
.table-of-context-page-header.entity-hero[data-hero-size='expanded'] {
  min-height: var(--entity-hero-expanded-height);
}
.table-of-context-page-header.entity-hero[data-entity-emphasis='detail'] {
  min-height: 0;
  border-color: var(--entity-detail-border);
}
.table-of-context-page-header.entity-hero--embedded {
  padding: 0;
}
.table-of-context-page-header.entity-hero :deep(h1) {
  margin: 0;
  color: var(--hero-heading);
  font-size: var(--font-size-page-title);
  line-height: var(--line-height-page-title);
  overflow-wrap: anywhere;
}
.table-of-context-page-header.entity-hero :deep(.entity-hero-icon) {
  display: inline-grid;
  width: var(--entity-hero-icon-size);
  height: var(--entity-hero-icon-size);
  flex: 0 0 var(--entity-hero-icon-size);
  place-items: center;
}
.table-of-context-page-header.entity-hero :deep(.entity-hero-icon svg),
.table-of-context-page-header.entity-hero :deep(.entity-hero-icon .icon),
.table-of-context-page-header.entity-hero :deep(.entity-hero-icon .entity-icon-badge__glyph) {
  width: var(--entity-hero-icon-glyph);
  height: var(--entity-hero-icon-glyph);
}
.table-of-context-page-header.entity-hero :deep(.table-of-context-brand-statement) {
  color: var(--hero-brand);
}
@media (max-width: 720px) {
  .table-of-context-page-header.entity-hero :deep(h1) {
    font-size: var(--font-size-section-title);
  }
  .table-of-context-page-header.entity-hero {
    padding: var(--space-4);
  }
  .table-of-context-page-header.entity-hero--embedded {
    padding: 0;
  }
}
</style>
