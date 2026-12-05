<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import {
  IconCheck,
  IconClock,
  IconMessages,
  IconPhoto,
  IconShieldCheck,
  IconSparkles,
  IconUserEdit,
} from '@tabler/icons-vue'
import BottomSheet from '@/components/BottomSheet.vue'
import { useUser } from '@/stores/useUser'
import { IDENTIFY_STATUS, useUnlockState } from '@/utils/unlockStage'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  me: { type: Object, default: null },
  verifications: { type: [Array, Object], default: null },
  feature: {
    type: String,
    default: 'photo',
    validator: (v) => ['photo', 'message', 'plus', 'general'].includes(v),
  },
  title: { type: String, default: '' },
  description: { type: String, default: '' },
  ctaLabel: { type: String, default: '' },
  ctaTo: { type: [String, Object], default: null },
  laterLabel: { type: String, default: 'あとで' },
  autoNavigate: { type: Boolean, default: true },
})

const emit = defineEmits(['update:modelValue', 'action', 'dismiss'])

const router = useRouter()
const userStore = useUser()

const isOpen = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
})

const unlock = useUnlockState(
  () => props.me ?? userStore.me,
  () => props.verifications,
)

const isPending = computed(() => unlock.value.identifyStatus === IDENTIFY_STATUS.PENDING)

const featureCopy = computed(() => {
  if (isPending.value) {
    return {
      title: '本人確認を審査中です',
      description: '承認が完了すると、鮮明な写真・トーク・プラスプロフィールが自動で解放されます。',
    }
  }
  if (!unlock.value.isProfileComplete) {
    return {
      title: 'プロフィール登録で出会いが広がります',
      description: '基本プロフィールと本人確認を完了すると、鮮明な写真の閲覧やトーク機能が解放されます。',
    }
  }
  switch (props.feature) {
    case 'message':
      return {
        title: '本人確認を完了してトークを始めましょう',
        description: '安心・安全なやり取りのため、本人確認が承認されるとマッチしたお相手とメッセージを送れるようになります。',
      }
    case 'plus':
      return {
        title: '本人確認でプラスプロフィールを解放',
        description: '価値観や結婚観など、より詳しいプラスプロフィールを閲覧できるようになります。',
      }
    case 'general':
      return {
        title: '本人確認で全機能を解放しましょう',
        description: '本人確認を完了すると、鮮明な写真・トーク・プラスプロフィールがすべて解放されます。',
      }
    case 'photo':
    default:
      return {
        title: '本人確認を完了すると鮮明な写真が見られます',
        description: 'お相手のプロフィール写真がくっきり表示され、マッチ後のメッセージ送信も解放されます。',
      }
  }
})

const resolvedTitle = computed(() => props.title || featureCopy.value.title)
const resolvedDescription = computed(() => props.description || featureCopy.value.description)
const resolvedCtaLabel = computed(
  () => props.ctaLabel || unlock.value.nextStep?.ctaLabel || '本人確認書類を提出する',
)
const resolvedCtaTo = computed(
  () => props.ctaTo || unlock.value.nextStep?.to || { name: 'profile-edit', hash: '#verification' },
)

const heroIcon = computed(() => {
  if (isPending.value) return IconClock
  if (!unlock.value.isProfileComplete) return IconUserEdit
  if (props.feature === 'message') return IconMessages
  if (props.feature === 'plus') return IconSparkles
  if (props.feature === 'photo') return IconPhoto
  return IconShieldCheck
})

const steps = computed(() => [
  {
    key: 'profile',
    label: '基本プロフィール入力',
    done: unlock.value.isProfileComplete,
    active: !unlock.value.isProfileComplete,
  },
  {
    key: 'verify',
    label: isPending.value ? '本人確認（審査中）' : '本人確認書類の提出',
    done: unlock.value.isVerified,
    active: unlock.value.isProfileComplete && !unlock.value.isVerified,
  },
])

function handlePrimary() {
  const payload = { step: unlock.value.nextStep, to: resolvedCtaTo.value }
  isOpen.value = false
  emit('action', payload)
  if (props.autoNavigate && resolvedCtaTo.value) {
    router.push(resolvedCtaTo.value)
  }
}

function handleDismiss() {
  isOpen.value = false
  emit('dismiss')
}
</script>

<template>
  <BottomSheet
    v-model="isOpen"
    :aria-label="resolvedTitle"
    :show-close="true"
    elevated
    @close="emit('dismiss')"
  >
    <div class="unlock-sheet">
      <div
        class="unlock-sheet__icon"
        :class="{ 'is-pending': isPending }"
        aria-hidden="true"
      >
        <component :is="heroIcon" :size="26" :stroke-width="1.75" />
      </div>

      <h2 class="unlock-sheet__title">{{ resolvedTitle }}</h2>
      <p class="unlock-sheet__desc">{{ resolvedDescription }}</p>

      <ol class="unlock-sheet__steps" aria-label="解放ステップ">
        <li
          v-for="(step, idx) in steps"
          :key="step.key"
          class="unlock-sheet__step"
          :class="{ 'is-done': step.done, 'is-active': step.active }"
        >
          <span class="unlock-sheet__step-badge tabular-nums" aria-hidden="true">
            <IconCheck v-if="step.done" :size="14" :stroke-width="2.25" />
            <template v-else>{{ idx + 1 }}</template>
          </span>
          <span class="unlock-sheet__step-label">{{ step.label }}</span>
        </li>
      </ol>

      <div class="unlock-sheet__actions">
        <button
          type="button"
          class="unlock-sheet__cta"
          @click="handlePrimary"
        >
          {{ resolvedCtaLabel }}
        </button>
        <button
          type="button"
          class="unlock-sheet__later"
          @click="handleDismiss"
        >
          {{ props.laterLabel }}
        </button>
      </div>
    </div>
  </BottomSheet>
</template>

<style scoped>
.unlock-sheet {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  padding-top: var(--space-1);
}

.unlock-sheet__icon {
  width: 52px;
  height: 52px;
  border-radius: var(--radius-pill);
  background: var(--brand-primary-soft);
  color: var(--brand-primary);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  margin-bottom: var(--space-3);
}

.unlock-sheet__icon.is-pending {
  background: var(--status-warning-soft);
  color: var(--status-warning);
}

.unlock-sheet__title {
  margin: 0 0 var(--space-2);
  font-size: var(--text-lg);
  font-weight: 700;
  line-height: 1.4;
  color: var(--text-primary);
  text-align: center;
}

.unlock-sheet__desc {
  margin: 0;
  font-size: var(--text-md);
  line-height: 1.65;
  color: var(--text-secondary);
  text-align: center;
}

.unlock-sheet__steps {
  width: 100%;
  margin: var(--space-5) 0 0;
  padding: var(--space-3) var(--space-4);
  list-style: none;
  background: var(--bg-subtle);
  border-radius: var(--radius-md);
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}

.unlock-sheet__step {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  font-size: var(--text-md);
  color: var(--text-secondary);
}

.unlock-sheet__step.is-active {
  color: var(--text-primary);
  font-weight: 600;
}

.unlock-sheet__step.is-done {
  color: var(--status-success);
}

.unlock-sheet__step-badge {
  width: 24px;
  height: 24px;
  border-radius: var(--radius-pill);
  background: var(--bg-surface);
  border: 1px solid var(--border-default);
  color: var(--text-secondary);
  font-size: var(--text-sm);
  font-weight: 600;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.unlock-sheet__step.is-active .unlock-sheet__step-badge {
  background: var(--brand-primary);
  border-color: var(--brand-primary);
  color: var(--text-inverse);
}

.unlock-sheet__step.is-done .unlock-sheet__step-badge {
  background: var(--status-success);
  border-color: var(--status-success);
  color: var(--text-inverse);
}

.unlock-sheet__step-label {
  text-align: left;
  line-height: 1.4;
}

.unlock-sheet__actions {
  width: 100%;
  margin-top: var(--space-6);
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.unlock-sheet__cta {
  width: 100%;
  min-height: var(--cta-h);
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius-pill);
  background: var(--brand-primary);
  color: var(--text-inverse);
  font-size: var(--text-md);
  font-weight: 600;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  user-select: none;
  transition: background-color var(--dur-fast) var(--ease-standard);
}

.unlock-sheet__cta:hover {
  background: var(--brand-primary-hover);
}

.unlock-sheet__later {
  width: 100%;
  min-height: var(--tap-min);
  padding: var(--space-2) var(--space-4);
  border-radius: var(--radius-pill);
  background: transparent;
  color: var(--text-secondary);
  font-size: var(--text-md);
  font-weight: 500;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  user-select: none;
  transition: background-color var(--dur-fast) var(--ease-standard),
              color var(--dur-fast) var(--ease-standard);
}

.unlock-sheet__later:hover {
  background: var(--bg-subtle);
  color: var(--text-primary);
}
</style>
