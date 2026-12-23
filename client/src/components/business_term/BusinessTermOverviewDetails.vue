<script setup lang="ts">
import TableOfContextDetailFacts from '../shared/TableOfContextDetailFacts.vue';
import TableOfContextDetailCard from '../shared/TableOfContextDetailCard.vue';
import type { BusinessTerm } from '../../services/businessTerms';
import type { BusinessTermOverview } from '../../services/generated/business_term_overview';
import UserLink from '../shared/UserLink.vue';

defineProps<{ term: BusinessTerm; overview: BusinessTermOverview }>();
</script>

<template>
  <TableOfContextDetailCard
    title="Details"
    class="business-term-overview-details"
    title-id="business-term-details-title"
    embedded
    :heading-level="3"
  >
    <div class="business-term-overview-details__columns">
      <TableOfContextDetailFacts layout="rows">
        <div>
          <!-- Business Terms identify their owning container as a Glossary. -->
          <dt>Glossary</dt>
          <dd>
            <a :href="`#glossary/${overview.collection.id}`">{{ overview.collection.name }}</a>
          </dd>
        </div>
        <div>
          <dt>Data domain</dt>
          <dd>
            <a :href="`#domains/${overview.data_domain.id}`">{{ overview.data_domain.name }}</a>
          </dd>
        </div>
        <div>
          <dt>Business owner</dt>
          <dd>
            <UserLink
              :user-id="overview.owner.id"
              :display-name="overview.owner.display_name"
              show-avatar
            />
          </dd>
        </div>
      </TableOfContextDetailFacts>
      <TableOfContextDetailFacts layout="rows">
        <div>
          <dt>Type</dt>
          <dd>Business term</dd>
        </div>
        <div>
          <dt>Parent term</dt>
          <dd>
            <a v-if="term.parent" :href="`#business-terms/${term.parent.id}`">{{
              term.parent.name
            }}</a
            ><span v-else>None</span>
          </dd>
        </div>
        <div>
          <dt>Related terms</dt>
          <dd>
            <ul v-if="overview.related_terms.length">
              <li v-for="related in overview.related_terms" :key="related.id">
                <a :href="`#business-terms/${related.id}`">{{ related.name }}</a>
              </li>
            </ul>
            <span v-else>No published related terms.</span>
            <a
              v-if="overview.related_term_count > overview.related_terms.length"
              :href="`#business-terms/${term.id}/relationships`"
              >View all ({{ overview.related_term_count }})</a
            >
          </dd>
        </div>
      </TableOfContextDetailFacts>
    </div>
  </TableOfContextDetailCard>
</template>

<style scoped>
/* The parent overview owns the card surface while Details keeps its own accessible heading. */
.business-term-overview-details__columns {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-5);
}
.business-term-overview-details__columns dd > ul {
  padding: 0;
  list-style: none;
}
.business-term-overview-details__columns ul + a {
  display: inline-block;
  margin-top: var(--space-2);
}
@media (max-width: 700px) {
  .business-term-overview-details__columns {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
