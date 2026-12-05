<script setup>
import { computed } from 'vue'
import {
  IconAlertTriangle,
  IconHeart,
  IconInfoCircle,
  IconLoader2,
} from '@tabler/icons-vue'
import BottomSheet from '@/components/BottomSheet.vue'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  title: { type: String, required: true },
  message: { type: String, default: '' },
  confirmLabel: { type: String, default: 'OK' },
  cancelLabel: { type: String, default: 'キャンセル' },
  mode: {
    type: String,
    default: 'confirm',
    validator: (v) => ['confirm', 'alert'].includes(v),
  },
  tone: {
    type: String,
    default: 'primary',
    validator: (v) => ['primary', 'danger', 'accent', 'warning'].includes(v),
  },
  loading: { type: Boolean, default: false },
  closeOnConfirm: { type: Boolean, default: true },
  closeOnBackdrop: { type: Boolean, default: true },
})

const emit = defineEmits(['update:modelValue', 'confirm', 'cancel'])

const isOpen = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
})

const toneIcon = computed(() => {
  if (props.tone === 'danger' || props.tone === 'warning') return IconAlertTriangle
  if (props.tone === 'accent') return IconHeart
  return IconInfoCircle
})

function handleCancel() {
  if (props.loading) return
  isOpen.value = false
  emit('cancel')
}

function handleConfirm() {
  if (props.loading) return
  emit('confirm')
  if (props.closeOnConfirm) {
    isOpen.value = false
  }
}

function handleSheetClose() {
  emit('cancel')
}
</script>

<template>
  <BottomSheet
    v-model="isOpen"
    :aria-label="props.title"
    :show-close="false"
    :close-on-backdrop="props.closeOnBackdrop && !props.loading"
    :close-on-esc="!props.loading"
    elevated
    @close="handleSheetClose"
  >
    <div class="cs-content">
      <div class="cs-icon" :class="`cs-icon--${props.tone}`" aria-hidden="true">
        <slot name="icon">
          <component :is="toneIcon" :size="24" :stroke-width="1.75" />
        </slot>
      </div>

      <h2 class="cs-title">{{ props.title }}</h2>
      <p v-if="props.message" class="cs-message">{{ props.message }}</p>

      <div v-if="$slots.default" class="cs-extra">
        <slot />
      </div>

      <div class="cs-actions">
        <button
          type="button"
          class="cs-btn cs-btn--confirm"
          :class="`cs-btn--${props.tone}`"
          :disabled="props.loading"
          @click="handleConfirm"
        >
          <IconLoader2 v-if="props.loading" :size="18" :stroke-width="2" class="cs-spin" aria-hidden="true" />
          <span>{{ props.confirmLabel }}</span>
        </button>

        <button
          v-if="props.mode === 'confirm'"
          type="button"
          class="cs-btn cs-btn--cancel"
          :disabled="props.loading"
          @click="handleCancel"
        >
          {{ props.cancelLabel }}
        </button>
      </div>
    </div>
  </BottomSheet>
</template>

<style scoped>
.cs-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  padding-top: var(--space-2);
}

.cs-icon {
  width: 48px;
  height: 48px;
  border-radius: var(--radius-pill);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  margin-bottom: var(--space-3);
}

.cs-icon--primary {
  background: var(--brand-primary-soft);
  color: var(--brand-primary);
}

.cs-icon--accent {
  background: var(--brand-accent-soft);
  color: var(--brand-accent-text);
}

.cs-icon--warning {
  background: var(--status-warning-soft);
  color: var(--status-warning);
}

.cs-icon--danger {
  background: var(--status-danger-soft);
  color: var(--status-danger);
}

.cs-title {
  margin: 0 0 var(--space-2);
  font-size: var(--text-lg);
  font-weight: 700;
  line-height: 1.4;
  color: var(--text-primary);
  text-align: center;
}

.cs-message {
  margin: 0;
  font-size: var(--text-md);
  line-height: 1.65;
  color: var(--text-secondary);
  text-align: center;
  white-space: pre-line;
}

.cs-extra {
  width: 100%;
  margin-top: var(--space-3);
}

.cs-actions {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  margin-top: var(--space-6);
}

.cs-btn {
  width: 100%;
  min-height: var(--cta-h);
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius-pill);
  font-size: var(--text-md);
  font-weight: 600;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-2);
  user-select: none;
  transition: background-color var(--dur-fast) var(--ease-standard),
              border-color var(--dur-fast) var(--ease-standard),
              opacity var(--dur-fast) var(--ease-standard);
}

.cs-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.cs-btn--primary {
  background: var(--brand-primary);
  color: var(--text-inverse);
}

.cs-btn--primary:hover:not(:disabled) {
  background: var(--brand-primary-hover);
}

.cs-btn--accent {
  background: var(--brand-accent-strong);
  color: var(--text-inverse);
}

.cs-btn--accent:hover:not(:disabled) {
  background: var(--brand-accent-hover);
}

.cs-btn--warning {
  background: var(--status-warning);
  color: var(--text-inverse);
}

.cs-btn--danger {
  background: var(--status-danger);
  color: var(--text-inverse);
}

.cs-btn--danger:hover:not(:disabled) {
  background: var(--status-danger-hover);
}

.cs-btn--cancel {
  background: var(--bg-surface);
  color: var(--text-primary);
  border: 1px solid var(--border-default);
}

.cs-btn--cancel:hover:not(:disabled) {
  background: var(--bg-subtle);
  border-color: var(--border-strong);
}

.cs-spin {
  animation: cs-rotate 0.8s linear infinite;
}

@keyframes cs-rotate {
  to {
    transform: rotate(360deg);
  }
}

@media (prefers-reduced-motion: reduce) {
  .cs-spin {
    animation: none;
  }
}
</style>
