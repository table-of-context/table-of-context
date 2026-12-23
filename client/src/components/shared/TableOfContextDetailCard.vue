<script setup lang="ts">
import { ChevronDown } from '@lucide/vue';
import { useId } from 'vue';

// A nested section can keep its document hierarchy without changing the visual title.
withDefaults(
  defineProps<{
    title: string;
    titleId?: string;
    // Use Case navigation can target a title without adding a tab stop.
    focusableTitle?: boolean;
    headingLevel?: 2 | 3;
    as?: 'section' | 'article' | 'nav' | 'aside' | 'details';
    // Nested groups share the parent surface while keeping a labelled heading.
    embedded?: boolean;
  }>(),
  { headingLevel: 2, as: 'section' },
);

// Repeated titles in the same workspace still label distinct regions.
const fallbackId = useId();
</script>

<template>
  <component
    :is="as"
    class="detail-card"
    :class="{ 'detail-card--embedded': embedded }"
    :aria-labelledby="$attrs['aria-label'] ? undefined : (titleId ?? fallbackId)"
  >
    <component :is="as === 'details' ? 'summary' : 'header'" class="detail-card__header">
      <div class="detail-card__identity">
        <span v-if="$slots.icon" class="detail-card__icon" aria-hidden="true"
          ><slot name="icon"
        /></span>
        <div class="detail-card__copy">
          <div class="detail-card__title-row">
            <component
              :is="headingLevel === 3 ? 'h3' : 'h2'"
              :id="titleId ?? fallbackId"
              :tabindex="focusableTitle ? -1 : undefined"
              class="detail-card__title"
              ><slot name="title">{{ title }}</slot></component
            >
            <slot name="badge" />
          </div>
          <div v-if="$slots.description" class="detail-card__description">
            <slot name="description" />
          </div>
        </div>
      </div>
      <div v-if="$slots.actions" class="detail-card__actions"><slot name="actions" /></div>
      <ChevronDown v-if="as === 'details'" class="detail-card__chevron" aria-hidden="true" />
    </component>
    <div v-if="$slots.default" class="detail-card__body"><slot /></div>
    <div v-if="$slots.footer" class="detail-card__footer"><slot name="footer" /></div>
  </component>
</template>

<style scoped>
/* The frame owns the content edges, even when a sibling card is taller. */
.detail-card {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  width: 100%;
  height: fit-content;
  min-width: 0;
  gap: var(--detail-card-gap);
  padding: var(--detail-card-inset);
  border: var(--border-width) solid var(--border-default);
  border-radius: var(--radius-card);
  background: var(--bg-surface);
  color: var(--fg-primary);
  font-family: var(--font-family);
  font-size: var(--font-size-body);
  line-height: var(--line-height-body);
  overflow-wrap: anywhere;
}

/* Embedded groups keep the heading rhythm inside a single parent frame. */
.detail-card--embedded {
  padding: 0;
  border: 0;
}
/* Native disclosures keep keyboard toggling and hide the body until expanded. */
details.detail-card {
  display: block;
}
summary.detail-card__header {
  cursor: pointer;
  list-style: none;
}
summary.detail-card__header:focus-visible {
  outline: var(--focus-width) solid var(--focus-ring);
  outline-offset: var(--focus-offset);
}
summary.detail-card__header::-webkit-details-marker {
  display: none;
}
.detail-card__chevron {
  width: var(--icon-size-small);
  height: var(--icon-size-small);
}
details[open] > summary.detail-card__header {
  margin-bottom: var(--detail-card-gap);
}
details[open] > summary .detail-card__chevron {
  transform: rotate(180deg);
}

/* Actions can wrap onto another line without lowering the title or covering the body. */
.detail-card__header,
.detail-card__actions,
.detail-card__title-row {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  gap: var(--space-2);
}
.detail-card__header {
  justify-content: space-between;
}
.detail-card__actions {
  max-width: 100%;
  font-size: var(--font-size-small);
  font-weight: var(--font-weight-semibold);
}

/* Only the title and its description follow the optional icon. */
.detail-card__identity {
  display: flex;
  min-width: 0;
  gap: var(--space-2);
  color: var(--fg-heading);
  font-size: var(--font-size-card-title);
  line-height: var(--line-height-heading);
}
.detail-card__icon {
  display: grid;
  place-items: center;
  flex: none;
  width: var(--entity-icon-md);
  height: 1lh;
}
.detail-card__icon > :slotted(svg) {
  width: 100%;
  height: var(--entity-icon-md);
}
.detail-card__copy {
  display: grid;
  min-width: 0;
  gap: var(--space-1);
}
.detail-card__title {
  margin: 0;
  font-size: inherit;
  font-weight: var(--font-weight-card-title);
  line-height: inherit;
  color: inherit;
}
/* Links and disclosure buttons keep the same typography as plain card titles. */
.detail-card__title > :slotted(a),
.detail-card__title > :slotted(button) {
  font: inherit;
}
.detail-card__description {
  color: var(--fg-secondary);
  font-size: var(--font-size-small);
  line-height: var(--line-height-body);
}

/* Keep spacing between content groups predictable without restyling nested lists or tables. */
.detail-card__body {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--detail-card-gap);
}
/* Native dialogs need their automatic margins to stay centered in the viewport. */
.detail-card__body > :slotted(:not(dialog)),
.detail-card__description > :slotted(*),
.detail-card__footer > :slotted(*) {
  margin-block: 0;
}
/* Conditional slot content can disappear while the parent keeps the slot mounted. */
.detail-card__body:empty,
.detail-card__description:empty,
.detail-card__footer:empty,
.detail-card__actions:empty,
.detail-card__icon:empty {
  display: none;
}
</style>

<style src="./detail-card-content.css"></style>
