<script setup lang="ts">
import TableOfContextPage from '../shared/TableOfContextPage.vue';
import type { HeroFamily } from '../shared/heroFamilies';
import TableOfContextDetailLayout from '../shared/TableOfContextDetailLayout.vue';
import type { BreadcrumbItem } from '../shared/breadcrumbRoutes';

defineProps<{
  heroFamily?: HeroFamily;
  heroGradient?: string;
  navigationScope?: 'page' | 'main';
  compositionPattern?: 'collection' | 'entity' | 'workspace';
  eyebrow: string;
  title: string;
  description: string;
  titleId: string;
  breadcrumbItems: BreadcrumbItem[];
  sidebarLabel: string;
  glossaryHero?: boolean;
  brandMessage?: string;
  fullWidth?: boolean;
  sidebarVariant?: 'compact' | 'expanded' | 'tools';
  showBrandStatement?: boolean;
}>();
// Inline collection editors may handle a same-route ancestor through their existing Cancel transition.
const emit = defineEmits<{ breadcrumbNavigate: [destination: string, event: MouseEvent] }>();
</script>

<template>
  <TableOfContextPage
    class="glossary-editor-page"
    :hero-family="heroFamily ?? (glossaryHero ? 'business-term' : 'glossary')"
    :gradient="heroGradient"
    :breadcrumbs="breadcrumbItems"
    :title-id="titleId"
    :title="title"
    :description="description"
    :eyebrow="eyebrow === title ? undefined : eyebrow"
    :brand-message="brandMessage"
    :show-brand-statement="showBrandStatement"
    @breadcrumb-navigate="(destination, event) => emit('breadcrumbNavigate', destination, event)"
  >
    <!-- Collection banners can supply artwork while ordinary editors inherit the family icon. -->
    <template v-if="$slots.banner" #header><slot name="banner" /></template>
    <template v-if="$slots.leading" #leading><slot name="leading" /></template>
    <template v-if="$slots.metadata" #status><slot name="metadata" /></template>
    <template v-if="$slots['header-action']" #actions><slot name="header-action" /></template>
    <template v-if="navigationScope === 'page'" #navigation><slot name="navigation" /></template>
    <TableOfContextDetailLayout
      :sidebar="fullWidth ? 'none' : (sidebarVariant ?? 'expanded')"
      class="glossary-editor-layout"
      :class="{
        'glossary-editor-layout--full': fullWidth,
        'glossary-editor-layout--editor': fullWidth,
      }"
    >
      <div class="glossary-editor-main">
        <slot v-if="navigationScope !== 'page'" name="navigation" />
        <slot />
      </div>
      <aside v-if="$slots.sidebar" class="glossary-editor-sidebar" :aria-label="sidebarLabel">
        <slot name="sidebar" />
      </aside>
    </TableOfContextDetailLayout>
    <!-- Wider sections follow the form and context rail in reading order. -->
    <slot name="after-layout" />
    <slot name="actions" />
  </TableOfContextPage>
</template>

<style scoped>
.glossary-editor-page {
  min-width: 0;
  padding-bottom: var(--space-9);
}
.glossary-editor-main,
.glossary-editor-sidebar {
  min-width: 0;
}
.glossary-editor-sidebar {
  display: grid;
  align-content: start;
  gap: var(--layout-card-gap);
}

@media (max-width: 1000px) {
  .glossary-editor-sidebar {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 700px) {
  .glossary-editor-page {
    padding-bottom: var(--space-7);
  }
  .glossary-editor-sidebar {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
