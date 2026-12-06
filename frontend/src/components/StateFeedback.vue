<script setup>
import { computed } from 'vue'
import {
  IconAlertCircle,
  IconInbox,
  IconLoader2,
  IconRefresh,
} from '@tabler/icons-vue'

const props = defineProps({
  state: {
    type: String,
    required: true,
    validator: (v) => ['loading', 'empty', 'error'].includes(v),
  },
  title: { type: String, default: '' },
  message: { type: String, default: '' },
  actionLabel: { type: String, default: '' },
  retryable: { type: Boolean, default: true },
  variant: {
    type: String,
    default: 'default',
    validator: (v) =>
      ['default', 'compact', 'skeleton-cards', 'skeleton-mini-cards', 'skeleton-list'].includes(v),
  },
  skeletonCount: { type: Number, default: 4 },
  icon: { type: [Object, Function], default: null },
})

const emit = defineEmits(['action', 'retry'])

const resolvedTitle = computed(() => {
  if (props.title) return props.title
  if (props.state === 'loading') return '読み込み中…'
  if (props.state === 'error') return '読み込みに失敗しました'
  return '該当するデータがありません'
})

const resolvedActionLabel = computed(() => {
  if (props.actionLabel) return props.actionLabel
  if (props.state === 'error' && props.retryable) return '再試行する'
  return ''
})

const emptyIcon = computed(() => props.icon || IconInbox)

function onActionClick() {
  emit('action')
  if (props.state === 'error') {
    emit('retry')
  }
}
</script>

<template>
  <!-- Loading: Skeleton Cards (2-col user card grid) -->
  <div
    v-if="props.state === 'loading' && props.variant === 'skeleton-cards'"
    class="sf-skeleton-cards"
    role="status"
    aria-live="polite"
    :aria-label="resolvedTitle"
  >
    <div v-for="n in props.skeletonCount" :key="n" class="sf-skeleton-card" aria-hidden="true">
      <div class="sf-shimmer sf-skeleton-photo" />
      <div class="sf-skeleton-card-body">
        <div class="sf-shimmer sf-skeleton-line sf-skeleton-line--title" />
        <div class="sf-shimmer sf-skeleton-line sf-skeleton-line--sub" />
      </div>
    </div>
  </div>

  <!-- Loading: Skeleton Mini Cards (2-col circular avatar grid) -->
  <div
    v-else-if="props.state === 'loading' && props.variant === 'skeleton-mini-cards'"
    class="sf-skeleton-mini-cards"
    role="status"
    aria-live="polite"
    :aria-label="resolvedTitle"
  >
    <div v-for="n in props.skeletonCount" :key="n" class="sf-skeleton-mini-card" aria-hidden="true">
      <div class="sf-shimmer sf-skeleton-mini-avatar" />
      <div class="sf-shimmer sf-skeleton-line sf-skeleton-line--mini-title" />
      <div class="sf-shimmer sf-skeleton-line sf-skeleton-line--mini-sub" />
      <div class="sf-shimmer sf-skeleton-mini-pill" />
    </div>
  </div>

  <!-- Loading: Skeleton List (chats / matches / mini rows) -->
  <div
    v-else-if="props.state === 'loading' && props.variant === 'skeleton-list'"
    class="sf-skeleton-list"
    role="status"
    aria-live="polite"
    :aria-label="resolvedTitle"
  >
    <div v-for="n in props.skeletonCount" :key="n" class="sf-skeleton-row" aria-hidden="true">
      <div class="sf-shimmer sf-skeleton-avatar" />
      <div class="sf-skeleton-row-lines">
        <div class="sf-shimmer sf-skeleton-line sf-skeleton-line--title" />
        <div class="sf-shimmer sf-skeleton-line sf-skeleton-line--sub" />
      </div>
    </div>
  </div>

  <!-- Loading: Spinner -->
  <div
    v-else-if="props.state === 'loading'"
    class="sf-box sf-box--loading"
    :class="{ 'is-compact': props.variant === 'compact' }"
    role="status"
    aria-live="polite"
  >
    <IconLoader2 :size="28" :stroke-width="1.75" class="sf-spinner" aria-hidden="true" />
    <p class="sf-loading-text">{{ resolvedTitle }}</p>
  </div>

  <!-- Error -->
  <div
    v-else-if="props.state === 'error'"
    class="sf-box sf-box--error"
    :class="{ 'is-compact': props.variant === 'compact' }"
    role="alert"
  >
    <div class="sf-error-icon" aria-hidden="true">
      <slot name="icon">
        <IconAlertCircle :size="28" :stroke-width="1.75" />
      </slot>
    </div>
    <p class="sf-title sf-title--error">{{ resolvedTitle }}</p>
    <p v-if="props.message" class="sf-message">{{ props.message }}</p>

    <div v-if="$slots.actions || resolvedActionLabel" class="sf-actions">
      <slot name="actions">
        <button type="button" class="sf-btn sf-btn--retry" @click="onActionClick">
          <IconRefresh :size="18" :stroke-width="1.75" aria-hidden="true" />
          <span>{{ resolvedActionLabel }}</span>
        </button>
      </slot>
    </div>
  </div>

  <!-- Empty -->
  <div
    v-else
    class="sf-box sf-box--empty"
    :class="{ 'is-compact': props.variant === 'compact' }"
  >
    <div class="sf-empty-icon" aria-hidden="true">
      <slot name="icon">
        <component :is="emptyIcon" :size="44" :stroke-width="1.5" />
      </slot>
    </div>
    <p class="sf-title">{{ resolvedTitle }}</p>
    <p v-if="props.message" class="sf-message">{{ props.message }}</p>

    <div v-if="$slots.actions || resolvedActionLabel" class="sf-actions">
      <slot name="actions">
        <button type="button" class="sf-btn sf-btn--soft" @click="onActionClick">
          {{ resolvedActionLabel }}
        </button>
      </slot>
    </div>
  </div>
</template>

<style scoped>
.sf-box {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: var(--space-8) var(--space-4);
  gap: var(--space-2);
}

.sf-box.is-compact {
  padding: var(--space-5) var(--space-4);
}

.sf-box--error {
  background: var(--status-danger-soft);
  border-radius: var(--radius-md);
  padding: var(--space-6) var(--space-4);
}

.sf-spinner {
  color: var(--brand-primary);
  animation: sf-rotate 0.85s linear infinite;
}

.sf-loading-text {
  margin: 0;
  font-size: var(--text-sm);
  font-weight: 500;
  color: var(--text-secondary);
}

.sf-empty-icon {
  color: var(--text-muted);
  margin-bottom: var(--space-1);
  display: inline-flex;
}

.sf-error-icon {
  color: var(--status-danger);
  margin-bottom: var(--space-1);
  display: inline-flex;
}

.sf-title {
  margin: 0;
  font-size: var(--text-base);
  font-weight: 600;
  line-height: 1.45;
  color: var(--text-primary);
  text-align: center;
}

.sf-title--error {
  color: var(--status-danger);
}

.sf-message {
  margin: 0;
  font-size: var(--text-md);
  line-height: 1.6;
  color: var(--text-secondary);
  text-align: center;
  max-width: 300px;
}

.sf-actions {
  margin-top: var(--space-3);
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: var(--space-2);
}

.sf-btn {
  min-height: var(--tap-min);
  padding: var(--space-2) var(--space-5);
  border-radius: var(--radius-pill);
  font-size: var(--text-md);
  font-weight: 600;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-2);
  user-select: none;
  transition: background-color var(--dur-fast) var(--ease-standard),
              border-color var(--dur-fast) var(--ease-standard);
}

.sf-btn--soft {
  background: var(--brand-primary-soft);
  color: var(--brand-primary);
}

.sf-btn--soft:hover {
  background: var(--bg-tint);
}

.sf-btn--retry {
  background: var(--bg-surface);
  color: var(--status-danger);
  border: 1px solid var(--border-default);
}

.sf-btn--retry:hover {
  background: var(--bg-subtle);
}

/* Skeletons */
.sf-shimmer {
  background: var(--bg-subtle);
  animation: sf-pulse 1.4s ease-in-out infinite;
}

.sf-skeleton-cards {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-3);
  padding: var(--space-2) 0;
}

.sf-skeleton-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  overflow: hidden;
}

.sf-skeleton-photo {
  width: 100%;
  aspect-ratio: 4 / 5;
}

.sf-skeleton-card-body {
  padding: var(--space-3);
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.sf-skeleton-mini-cards {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-3);
  padding: var(--space-2) 0;
}

.sf-skeleton-mini-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  padding: var(--space-4) var(--space-3);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--space-2);
}

.sf-skeleton-mini-avatar {
  width: 84px;
  height: 84px;
  border-radius: var(--radius-pill);
  margin-bottom: var(--space-1);
}

.sf-skeleton-line--mini-title {
  width: 64%;
}

.sf-skeleton-line--mini-sub {
  width: 48%;
}

.sf-skeleton-mini-pill {
  width: 72%;
  height: 24px;
  border-radius: var(--radius-pill);
  margin-top: var(--space-1);
}

.sf-skeleton-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding: var(--space-2) 0;
}

.sf-skeleton-row {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  min-height: 72px;
  padding: var(--space-3) var(--space-4);
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
}

.sf-skeleton-avatar {
  width: 48px;
  height: 48px;
  border-radius: var(--radius-pill);
  flex-shrink: 0;
}

.sf-skeleton-row-lines {
  flex: 1 1 auto;
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.sf-skeleton-line {
  height: 12px;
  border-radius: var(--radius-pill);
}

.sf-skeleton-line--title {
  width: 68%;
}

.sf-skeleton-line--sub {
  width: 44%;
}

@keyframes sf-rotate {
  to {
    transform: rotate(360deg);
  }
}

@keyframes sf-pulse {
  0%, 100% {
    opacity: 1;
  }
  50% {
    opacity: 0.48;
  }
}

@media (prefers-reduced-motion: reduce) {
  .sf-spinner,
  .sf-shimmer {
    animation: none;
  }
}
</style>
