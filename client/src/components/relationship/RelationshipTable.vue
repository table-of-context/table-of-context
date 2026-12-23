<script setup lang="ts">
import '../../styles/tables.css';
import TableOfContextDetailCard from '../shared/TableOfContextDetailCard.vue';
import { computed } from 'vue';
import { ArrowDownLeft, ArrowRight, Network } from '@lucide/vue';
import type { TermRelationship } from '../../services/relationships';
import { ENTITY_VISUALS } from '../shared/entityVisuals';
import EntityIcon from '../shared/EntityIcon.vue';
import RelationshipCriticalityBadge from './RelationshipCriticalityBadge.vue';
import RelationshipStateBadge from './RelationshipStateBadge.vue';

const props = defineProps<{
  rows: TermRelationship[];
  incoming?: boolean;
  dense?: boolean;
  embedded?: boolean;
  businessLayer: boolean;
  glossaryNames: Map<number, string>;
  canManage: boolean;
}>();
const title = computed(() =>
  props.incoming ? 'Incoming relationships' : 'Outgoing relationships',
);
const relatedLabel = computed(
  () => `${props.incoming ? 'Source' : 'Target'} ${props.businessLayer ? 'concept' : 'term'}`,
);
const ownerLabel = computed(() => `Owning ${props.businessLayer ? 'collection' : 'glossary'}`);
const conceptNoun = computed(() => (props.businessLayer ? 'concept' : 'term'));
// Incoming uses the configured inverse wording, but never reverses the underlying criticality.
const relationLabel = (row: TermRelationship) =>
  props.incoming ? (row.type_inverse_label ?? `${row.type_label} (incoming)`) : row.type_label;
const related = (row: TermRelationship) =>
  props.incoming
    ? {
        id: row.subject_term_id,
        name: row.subject_name,
        kind: row.subject_kind ?? 'business_term',
        glossary: row.subject_glossary_id,
      }
    : {
        id: row.object_term_id,
        name: row.object_name,
        kind: row.object_kind ?? 'business_term',
        glossary: row.object_glossary_id,
      };
const glossaryName = (id: number) =>
  props.glossaryNames.get(id) ?? `Another ${props.businessLayer ? 'collection' : 'glossary'}`;
</script>

<template>
  <TableOfContextDetailCard
    :title="title"
    :aria-label="title"
    class="relationship-overview"
    :class="{ 'relationship-overview--dense': dense }"
    :heading-level="3"
    :embedded="embedded"
  >
    <template #icon
      ><component
        :is="incoming ? ArrowDownLeft : ArrowRight"
        class="relationship-overview__direction"
        :class="{ 'relationship-overview__direction--incoming': incoming }"
        aria-hidden="true"
    /></template>
    <template #description
      ><p>
        {{
          incoming
            ? `These are relationships where this ${conceptNoun} is the target. They show which ${conceptNoun}s are related to this ${conceptNoun}.`
            : `These are relationships where this ${conceptNoun} is the subject. They show how this ${conceptNoun} is related to other ${conceptNoun}s.`
        }}
      </p></template
    >
    <template #actions><slot name="header-actions" /></template>
    <p v-if="!rows.length" class="relationship-overview__empty">
      {{
        incoming
          ? `No other ${conceptNoun}s point to this ${conceptNoun}.`
          : `This ${conceptNoun} has no outgoing relationships.`
      }}
    </p>
    <table
      v-else
      class="table-of-context-table relationship-overview__table"
      :class="{
        'relationship-overview__table--actions': canManage,
        'table-of-context-table--compact': dense,
      }"
    >
      <caption class="sr-only">
        {{
          title
        }}
      </caption>
      <thead>
        <tr>
          <th scope="col">Relationship</th>
          <th scope="col">{{ relatedLabel }}</th>
          <th scope="col">Type</th>
          <th scope="col">Critical in this context</th>
          <th scope="col">State</th>
          <th scope="col">{{ ownerLabel }}</th>
          <th v-if="canManage" scope="col">Actions</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="row in rows" :key="row.id" :data-relationship-id="row.id">
          <td data-label="Relationship">
            <span class="relationship-overview__predicate"
              ><Network aria-hidden="true" />{{ relationLabel(row) }}</span
            >
          </td>
          <td :data-label="relatedLabel">
            <a class="relationship-overview__concept" :href="`#business-terms/${related(row).id}`"
              ><EntityIcon :entity-type="related(row).kind" size="sm" /><span
                ><strong>{{ related(row).name }}</strong
                ><small v-if="dense">
                  {{ ENTITY_VISUALS[related(row).kind].label }} ·
                  {{ glossaryName(related(row).glossary) }}
                </small>
                <template v-else>
                  <small>{{ ENTITY_VISUALS[related(row).kind].label }}</small>
                  <small>{{ glossaryName(related(row).glossary) }}</small>
                </template></span
              ></a
            >
          </td>
          <td data-label="Type">{{ row.type_label }}</td>
          <td data-label="Critical in this context">
            <RelationshipCriticalityBadge :critical="row.is_critical" />
          </td>
          <td data-label="State"><RelationshipStateBadge :relationship="row" /></td>
          <td :data-label="ownerLabel">{{ glossaryName(row.owning_glossary_id) }}</td>
          <td v-if="canManage" data-label="Actions"><slot name="actions" :row="row" /></td>
        </tr>
      </tbody>
    </table>
  </TableOfContextDetailCard>
</template>

<style scoped>
.relationship-overview__empty {
  font-size: var(--font-size-caption);
  color: var(--fg-secondary);
}
.relationship-overview__direction {
  color: var(--status-info);
}
.relationship-overview__table {
  width: 100%;
  border-collapse: collapse;
  table-layout: fixed;
  font-size: var(--font-size-caption);
  color: var(--fg-primary);
}
.relationship-overview__direction--incoming {
  color: var(--status-success);
  background: var(--status-success-bg);
}
.relationship-overview__table :deep(.table-of-context-status-badge) {
  max-width: 100%;
  white-space: normal;
}
.relationship-overview__table th:nth-child(2) {
  width: 22%;
}
.relationship-overview__table--actions th:last-child {
  width: 8%;
}
.relationship-overview__concept {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  color: var(--link-color);
  text-decoration: none;
}
.relationship-overview__concept > span {
  min-width: 0;
}
.relationship-overview__concept small {
  display: block;
  color: var(--fg-secondary);
  margin-top: var(--space-1);
}
.relationship-overview__predicate {
  display: inline-flex;
  gap: var(--space-2);
  align-items: center;
}
.relationship-overview__predicate svg {
  width: var(--icon-size-small);
  height: var(--icon-size-small);
  flex-shrink: 0;
  color: var(--link-color);
}
.relationship-overview--dense .relationship-overview__concept small {
  margin-top: 0;
}
@media (max-width: 1200px) {
  .relationship-overview__table,
  .relationship-overview__table tbody {
    display: block;
  }
  .relationship-overview__table thead {
    display: none;
  }
  .relationship-overview__table tr {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: var(--space-2) var(--space-3);
    padding: var(--space-3) 0;
    border-top: var(--border-width) solid var(--border-subtle);
  }
  .relationship-overview__table td {
    display: flex;
    flex-wrap: wrap;
    min-width: 0;
    align-items: center;
    gap: var(--space-1) var(--space-2);
    border: 0;
    padding: var(--space-1);
  }
  .relationship-overview__table td::before {
    content: attr(data-label);
    width: 100%;
    color: var(--fg-secondary);
    font-size: var(--font-size-badge);
  }
  .relationship-overview__table td:nth-child(2) {
    grid-row: 1;
    grid-column: 1 / -1;
  }
}
@media (max-width: 420px) {
  .relationship-overview__table tr {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
