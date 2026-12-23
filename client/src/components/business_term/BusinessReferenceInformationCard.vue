<script setup lang="ts">
import TableOfContextDetailFacts from '../shared/TableOfContextDetailFacts.vue';
import { ExternalLink } from '@lucide/vue';
import type { BusinessTerm } from '../../services/businessTerms';
import TableOfContextDetailCard from '../shared/TableOfContextDetailCard.vue';

defineProps<{ term: BusinessTerm }>();
</script>

<template>
  <TableOfContextDetailCard
    v-if="term.authoritative_concept"
    class="business-reference-information"
    title="Reference information"
    title-id="business-reference-information-title"
  >
    <TableOfContextDetailFacts layout="rows" divided>
      <div>
        <dt>ID (this reference)</dt>
        <dd>{{ term.id }}</dd>
      </div>
      <div>
        <dt>References</dt>
        <dd>
          <a :href="`#business-terms/${term.authoritative_concept.id}`"
            >{{ term.authoritative_concept.id }} <ExternalLink aria-hidden="true"
          /></a>
        </dd>
      </div>
      <div>
        <dt>Original item</dt>
        <dd>
          <a :href="`#business-terms/${term.authoritative_concept.id}`"
            >{{ term.authoritative_concept.name }} <ExternalLink aria-hidden="true"
          /></a>
        </dd>
      </div>
      <div>
        <dt>Original collection</dt>
        <dd>
          <a :href="`#business-layer/collections/${term.authoritative_concept.collection.id}`"
            >{{ term.authoritative_concept.collection.name }} <ExternalLink aria-hidden="true"
          /></a>
        </dd>
      </div>
      <div>
        <dt>Original domain</dt>
        <dd>
          <a :href="`#domains/${term.authoritative_concept.data_domain.id}`">{{
            term.authoritative_concept.data_domain.name
          }}</a>
        </dd>
      </div>
    </TableOfContextDetailFacts>
  </TableOfContextDetailCard>
</template>

<style scoped>
svg {
  display: inline;
  width: var(--icon-size-small);
  height: var(--icon-size-small);
  vertical-align: middle;
}
</style>
