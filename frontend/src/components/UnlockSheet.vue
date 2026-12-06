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
const isRejected = computed(() => unlock.value.identifyStatus === IDENTIFY_STATUS.REJECTED)
const missingLabels = computed(() => unlock.value.missingBasicFieldLabels || [])

const PLUS_CONDITIONS_TEXT =
  'プラスプロフィールは、双方の本人確認・マッチ成立・お相手の公開同意・プラスプロフィールオプション加入のすべてが揃うと閲覧できます。'

const isVerifiedPlusHint = computed(() => props.feature === 'plus' && unlock.value.isVerified)

const featureCopy = computed(() => {
  if (isVerifiedPlusHint.value) {
    return {
      title: 'プラスプロフィールの閲覧条件',
      description: PLUS_CONDITIONS_TEXT,
    }
  }

  if (isPending.value) {
    return {
      title: '本人確認を審査中です',
      description:
        props.feature === 'plus'
          ? `承認後、${PLUS_CONDITIONS_TEXT}`
          : '確認が完了すると、マッチしたお相手とすぐにメッセージを送れるようになります。',
    }
  }

  if (isRejected.value) {
    return {
      title: '本人確認書類の再提出をお願いします',
      description:
        props.feature === 'plus'
          ? `再提出が承認されると本人確認が完了します。${PLUS_CONDITIONS_TEXT}`
          : '鮮明な書類画像を再提出いただき承認されると、お相手とメッセージを送れるようになります。',
    }
  }

  if (!unlock.value.basicProfileComplete) {
    if (props.feature === 'message') {
      return {
        title: 'メッセージを送るにはあと2ステップ',
        description:
          '基本プロフィール入力と本人確認を完了すると、安心・安全にお相手とのメッセージ交換が解放されます。',
      }
    }
    if (props.feature === 'plus') {
      return {
        title: 'プラスプロフィールを見るには',
        description: `まずは基本プロフィールと本人確認を完了しましょう。${PLUS_CONDITIONS_TEXT}`,
      }
    }
    return {
      title: 'プロフィールと本人確認で体験が広がります',
      description:
        'まずは自由にお相手を探せます。基本プロフィールと本人確認を完了すると、マッチ後のメッセージ交換が解放されます。',
    }
  }

  switch (props.feature) {
    case 'message':
      return {
        title: '本人確認を完了してメッセージを始めましょう',
        description:
          '安心・安全なやり取りのため、公的書類による本人確認が承認されると、お相手へメッセージを送れるようになります。',
      }
    case 'plus':
      return {
        title: 'プラスプロフィールの閲覧条件',
        description: PLUS_CONDITIONS_TEXT,
      }
    case 'general':
      return {
        title: '本人確認を完了しましょう',
        description:
          '本人確認を完了すると、マッチしたお相手と安心・安全にメッセージを交換できます。',
      }
    case 'photo':
    default:
      return {
        title: '本人確認を完了しましょう',
        description:
          '公的書類による本人確認が完了すると、信頼ランクが上がり、マッチ後のメッセージ送信も解放されます。',
      }
  }
})

const resolvedTitle = computed(() => props.title || featureCopy.value.title)
const resolvedDescription = computed(
  () => props.description || featureCopy.value.description || unlock.value.nextStep?.description || '',
)
const resolvedCtaLabel = computed(() => {
  if (props.ctaLabel) return props.ctaLabel
  if (isVerifiedPlusHint.value) return 'プラスオプションを確認する'
  return unlock.value.nextStep?.ctaLabel || '本人確認書類を提出する'
})
const resolvedCtaTo = computed(() => {
  if (props.ctaTo) return props.ctaTo
  if (isVerifiedPlusHint.value) return '/plan/checkout'
  return unlock.value.nextStep?.to || '/profile/edit#verification'
})

const heroIcon = computed(() => {
  if (isPending.value) return IconClock
  if (props.feature === 'message') return IconMessages
  if (!unlock.value.basicProfileComplete) return IconUserEdit
  if (props.feature === 'plus') return IconSparkles
  if (props.feature === 'photo') return IconPhoto
  return IconShieldCheck
})

const steps = computed(() => [
  {
    key: 'basic_profile',
    label: unlock.value.basicProfileComplete
      ? '基本プロフィール入力（完了）'
      : `基本プロフィール入力（あと${missingLabels.value.length || 1}項目）`,
    done: unlock.value.basicProfileComplete,
    active: !unlock.value.basicProfileComplete,
  },
  {
    key: 'identify',
    label: isPending.value
      ? '本人確認書類の提出（審査中）'
      : isRejected.value
        ? '本人確認書類の再提出'
        : '本人確認書類の提出',
    done: unlock.value.isVerified,
    active: unlock.value.basicProfileComplete && !unlock.value.isVerified,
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
        :class="{ 'is-pending': isPending, 'is-rejected': isRejected }"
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

      <!-- 未入力の基本プロフィール項目チップ（Lv0時） -->
      <div v-if="!unlock.basicProfileComplete && missingLabels.length" class="unlock-sheet__missing">
        <p class="unlock-sheet__missing-title">未入力の基本項目</p>
        <div class="unlock-sheet__missing-chips">
          <span v-for="label in missingLabels" :key="label" class="unlock-sheet__missing-chip">
            {{ label }}
          </span>
        </div>
      </div>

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

.unlock-sheet__icon.is-rejected {
  background: var(--status-danger-soft);
  color: var(--status-danger);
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

.unlock-sheet__missing {
  width: 100%;
  margin-top: var(--space-3);
  text-align: left;
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.unlock-sheet__missing-title {
  margin: 0;
  font-size: var(--text-xs);
  font-weight: 600;
  color: var(--text-muted);
}

.unlock-sheet__missing-chips {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
}

.unlock-sheet__missing-chip {
  padding: var(--space-1) var(--space-3);
  border-radius: var(--radius-pill);
  background: var(--brand-primary-soft);
  color: var(--brand-primary);
  font-size: var(--text-xs);
  font-weight: 600;
  line-height: 1.3;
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
