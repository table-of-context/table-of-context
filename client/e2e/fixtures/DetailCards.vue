<script setup lang="ts">
import { ref } from 'vue';
import { Users } from '@lucide/vue';
import DescriptionPreview from '../../src/components/shared/DescriptionPreview.vue';
import TableOfContextDetailFacts from '../../src/components/shared/TableOfContextDetailFacts.vue';
import TableOfContextDetailCard from '../../src/components/shared/TableOfContextDetailCard.vue';
import TableOfContextStatusBadge from '../../src/components/shared/TableOfContextStatusBadge.vue';

// Switching content inside a mounted card exposes any unexpected shifts in its heading.
const state = ref<'loading' | 'empty' | 'error' | 'ready'>('loading');
</script>

<template>
  <div class="card-examples">
    <h1>Data product</h1>
    <TableOfContextDetailCard title="Description">
      <p>Customer accounts and transactions.</p>
    </TableOfContextDetailCard>
    <TableOfContextDetailCard title="Ownership and responsibilities" title-id="ownership">
      <template #icon><Users /></template>
      <template #badge><TableOfContextStatusBadge label="Published" tone="success" /></template>
      <template #description><p>Accountability for this data product.</p></template>
      <template #actions>
        <button type="button" class="button button-secondary" @click="state = 'empty'">
          Refresh assets
        </button>
        <button type="button" class="button" disabled>Edit</button>
      </template>
      <p>Data product owner</p>
      <p>Customer operations</p>
      <template #footer><a href="#assets">View linked assets</a></template>
    </TableOfContextDetailCard>
    <TableOfContextDetailCard title="Linked assets" title-id="assets" :heading-level="3">
      <p v-if="state === 'loading'" role="status">Loading assets…</p>
      <p v-else-if="state === 'empty'">No linked assets.</p>
      <p v-else-if="state === 'error'" role="alert">Assets unavailable.</p>
      <p v-else>customer_account_transaction_history_by_statement_period</p>
      <template #footer>
        <button v-if="state === 'empty'" type="button" class="button" @click="state = 'error'">
          Reload
        </button>
        <button v-if="state === 'error'" type="button" class="button" @click="state = 'ready'">
          Retry
        </button>
      </template>
    </TableOfContextDetailCard>
    <TableOfContextDetailCard title="Publication facts">
      <TableOfContextDetailFacts layout="rows" divided>
        <div>
          <dt>Domain</dt>
          <dd><a href="#domain">CustomerAccountTransactionHistoryAndServiceResponsibility</a></dd>
        </div>
        <div>
          <dt>Published</dt>
          <dd><time datetime="2026-03-19">19 Mar 2026</time></dd>
        </div>
      </TableOfContextDetailFacts>
      <TableOfContextDetailFacts :columns="2">
        <div>
          <dt>Issues</dt>
          <dd>0<small>Open issues</small></dd>
        </div>
        <div>
          <dt>Certified</dt>
          <dd>No</dd>
        </div>
      </TableOfContextDetailFacts>
      <DescriptionPreview
        text="This data product brings customer account activity and service history together. Teams use it to identify recurring issues and check which accounts need follow-up."
      />
    </TableOfContextDetailCard>
  </div>
</template>

<style scoped>
/* The page owns the space between neighbouring cards. */
.card-examples {
  display: grid;
  gap: var(--layout-card-gap);
  max-width: var(--editor-form-max-width);
  margin-inline: auto;
  padding: var(--space-4);
}
.card-examples h1 {
  margin: 0;
}
.card-examples a {
  color: var(--link-color);
  text-decoration: underline;
}
</style>
