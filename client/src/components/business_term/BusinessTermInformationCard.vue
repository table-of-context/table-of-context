<script setup lang="ts">
import TableOfContextDetailFacts from '../shared/TableOfContextDetailFacts.vue';
import TableOfContextDetailCard from '../shared/TableOfContextDetailCard.vue';
import type { BusinessTerm } from '../../services/businessTerms';
import BusinessTermStatusBadge from './BusinessTermStatusBadge.vue';

defineProps<{ term: BusinessTerm; publication?: boolean }>();

function formatDate(value: string | undefined) {
  if (!value) return '';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return '';
  return new Intl.DateTimeFormat('en-GB', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date);
}
</script>

<template>
  <TableOfContextDetailCard
    :title="
      term.kind === 'business_object'
        ? 'Object information'
        : term.kind === 'business_attribute'
          ? 'Attribute information'
          : 'Term information'
    "
    class="business-term-information"
    title-id="business-term-information-title"
  >
    <TableOfContextDetailFacts layout="rows" divided>
      <div>
        <dt>ID</dt>
        <dd>{{ term.id }}</dd>
      </div>
      <div v-if="formatDate(term.created_at)">
        <dt>Created</dt>
        <dd>
          <time :datetime="term.created_at">{{ formatDate(term.created_at) }}</time>
        </dd>
      </div>
      <div v-if="formatDate(term.updated_at)">
        <dt>Last updated</dt>
        <dd>
          <time :datetime="term.updated_at">{{ formatDate(term.updated_at) }}</time>
        </dd>
      </div>
      <template v-if="publication">
        <div>
          <dt>Status</dt>
          <dd><BusinessTermStatusBadge :status="term.status" /></dd>
        </div>
        <div>
          <dt>Published version</dt>
          <dd>{{ term.published_revision_id ? term.version : 'Not published' }}</dd>
        </div>
      </template>
    </TableOfContextDetailFacts>
  </TableOfContextDetailCard>
</template>
