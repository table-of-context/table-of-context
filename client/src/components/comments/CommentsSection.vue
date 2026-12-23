<script setup lang="ts">
import TableOfContextDetailCard from '../shared/TableOfContextDetailCard.vue';
import { anonymousVisitor, requestSignIn } from '../../services/accessState';
import { nextTick, provide, ref, toRef, watch } from 'vue';
import { commentsKey, useComments } from '../../composables/useComments';
import type { EntityType } from '../../services/commentsApi';
import CommentThread from './CommentThread.vue';
import CommentComposer from './CommentComposer.vue';
import './comments.css';
const props = withDefaults(
  defineProps<{
    entityType: EntityType;
    entityId: number;
    title?: string;
    anonymousActionLabel?: string;
    composerPlaceholder?: string;
  }>(),
  {
    title: 'Comments',
    anonymousActionLabel: 'Add comment',
    composerPlaceholder: 'Share a question or observation...',
  },
);
const discussion = useComments(
  toRef(() => props.entityType),
  toRef(() => props.entityId),
);
provide(commentsKey, discussion);
const { roots, viewer, count, notice, hasMore } = discussion;
const composing = ref(false);
const addAction = ref<HTMLButtonElement | null>(null);
async function closeComposer() {
  // Return focus to Add comment after saving or cancelling the inline form.
  composing.value = false;
  await nextTick();
  addAction.value?.focus();
}
watch(
  () => [props.entityType, props.entityId],
  () => {
    composing.value = false;
  },
);
</script>
<template>
  <!-- The landmark name stays stable as replies change the visible count. -->
  <TableOfContextDetailCard
    class="comments-section"
    aria-label="Comments"
    :aria-busy="roots.loading"
    :title="viewer.id ? `${title} (${count})` : title"
  >
    <template v-if="$slots.icon" #icon><slot name="icon" /></template>
    <template #actions>
      <button
        v-if="viewer.canPost || anonymousVisitor"
        ref="addAction"
        type="button"
        class="comment-button comment-button--primary"
        :disabled="composing"
        @click="anonymousVisitor ? requestSignIn() : (composing = true)"
      >
        {{ anonymousVisitor ? anonymousActionLabel : 'Add comment' }}
      </button>
    </template>
    <p v-if="anonymousVisitor" class="comment-empty">Sign in to read and join the conversation.</p>
    <p v-if="notice" class="comment-notice" role="status">{{ notice }}</p>
    <p v-if="roots.loading && !roots.items.length" class="comment-loading" role="status">
      Loading comments…
    </p>
    <p v-if="roots.error" class="comment-error" role="alert">
      {{ roots.error }}
      <button
        type="button"
        class="comment-link"
        :disabled="roots.loading"
        @click="discussion.load()"
      >
        Retry comments
      </button>
    </p>
    <p v-else-if="!anonymousVisitor && !roots.loading && !roots.items.length" class="comment-empty">
      No comments yet. Start the conversation.
    </p>
    <div v-if="roots.items.length" class="comment-roots">
      <CommentThread v-for="comment in roots.items" :key="comment.id" :comment="comment" />
    </div>
    <button
      v-if="hasMore"
      type="button"
      class="comment-link comment-load-more"
      :disabled="roots.loading"
      @click="discussion.load()"
    >
      {{ roots.loading ? 'Loading comments…' : 'Load more comments' }}
    </button>
    <CommentComposer
      v-if="composing"
      mode="create"
      :placeholder="composerPlaceholder"
      :viewer-name="viewer.name"
      :submit="(body) => discussion.post(body)"
      @cancel="closeComposer"
      @saved="closeComposer"
    />
  </TableOfContextDetailCard>
</template>
