<!-- src/components/ProfileChecklist.vue -->
<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  IconAward,
  IconChartBar,
  IconCheck,
  IconChevronDown,
  IconChevronRight,
  IconCircleCheckFilled,
  IconClock,
  IconCrown,
  IconHeartPlus,
  IconShieldCheck,
  IconUserEdit,
} from '@tabler/icons-vue'
import BottomSheet from '@/components/BottomSheet.vue'
import UnlockSheet from '@/components/UnlockSheet.vue'
import { IDENTIFY_STATUS, useUnlockState } from '@/utils/unlockStage'

const router = useRouter()

const props = defineProps({
  me: { type: Object, required: true },
  fields: { type: Array, required: true },
  customValues: { type: Object, required: true },
  verifications: { type: [Array, Object], default: null },
})

const unlock = useUnlockState(
  () => props.me,
  () => props.verifications,
)

const isVerified = computed(() => unlock.value.isVerified)
const identifyStatus = computed(() => unlock.value.identifyStatus)
const missingBasicLabels = computed(() => unlock.value.missingBasicFieldLabels)
const missingFixedCnt = computed(() => unlock.value.missingBasicFields.length)

const missingCustomCnt = computed(() => {
  const req = props.fields.filter((f) => Boolean(f.required))
  if (!req.length) return 0
  return req.reduce((n, f) => {
    const raw = props.customValues[f.field_key]
    const val = raw == null ? '' : String(raw).trim()
    return n + (val ? 0 : 1)
  }, 0)
})

const missingTotal = computed(() => missingFixedCnt.value + missingCustomCnt.value)
const allFilled = computed(() => unlock.value.basicProfileComplete && missingCustomCnt.value === 0)

const lciqDone = computed(() => {
  const score = props.me?.lciq_score
  return (score !== null && score !== undefined && String(score).trim() !== '') || Boolean(props.me?.lciq_image_url)
})

const singleStatus = computed(() => {
  if (props.me?.trust_tier === 'gold' || props.me?.unlock?.trust_tier === 'gold') {
    return IDENTIFY_STATUS.APPROVED
  }
  const rows = Array.isArray(props.verifications)
    ? props.verifications
    : (props.verifications?.results || props.verifications?.items || [])
  const singleRows = rows.filter((r) => r?.doc_type === 'single')
  if (!singleRows.length) return IDENTIFY_STATUS.NONE
  if (singleRows.some((r) => r?.status === IDENTIFY_STATUS.APPROVED)) return IDENTIFY_STATUS.APPROVED
  if (singleRows.some((r) => r?.status === IDENTIFY_STATUS.PENDING)) return IDENTIFY_STATUS.PENDING
  if (singleRows.some((r) => r?.status === IDENTIFY_STATUS.REJECTED)) return IDENTIFY_STATUS.REJECTED
  return IDENTIFY_STATUS.NONE
})

const singleDone = computed(() => singleStatus.value === IDENTIFY_STATUS.APPROVED)

const currentTrustTier = computed(() => {
  const apiTier = props.me?.trust_tier || props.me?.unlock?.trust_tier
  if (apiTier === 'gold' || apiTier === 'coral' || apiTier === 'navy' || apiTier === 'none') {
    return apiTier
  }
  if (unlock.value.basicProfileComplete && lciqDone.value && isVerified.value && singleDone.value) {
    return 'gold'
  }
  if (unlock.value.basicProfileComplete && lciqDone.value && isVerified.value) {
    return 'coral'
  }
  if (unlock.value.basicProfileComplete) {
    return 'navy'
  }
  return 'none'
})

const isGold = computed(() => currentTrustTier.value === 'gold')

const trustSteps = computed(() => {
  const tierOrder = { none: 0, navy: 1, coral: 2, gold: 3 }
  const current = tierOrder[currentTrustTier.value] || 0
  return [
    { key: 'navy', label: '基本プロフ', ring: 'ネイビー', done: current >= 1, active: current === 0 },
    { key: 'coral', label: 'LCIQ・本人確認', ring: 'コーラル', done: current >= 2, active: current === 1 },
    { key: 'gold', label: '独身証明', ring: 'ゴールド', done: current >= 3, active: current === 2 },
  ]
})

const isStandard = computed(() => {
  const p = props.me?.plan
  const exp = props.me?.plan_expiry ? new Date(props.me.plan_expiry) : null
  return p === 'standard' && exp && exp > new Date()
})

const plusFilled = computed(() => {
  const plusDefs = props.fields.filter((f) => f.category === 'plus')
  if (!plusDefs.length) return true
  return plusDefs.some((f) => {
    const raw = props.customValues[f.field_key]
    const val = raw == null ? '' : String(raw).trim()
    return Boolean(val)
  })
})

const verifyTaskMeta = computed(() => {
  if (isVerified.value || identifyStatus.value === IDENTIFY_STATUS.APPROVED) {
    return {
      title: '本人確認を済ませる',
      sub: '承認済み（コーラルリング条件クリア）',
      statusLabel: '承認済み',
      statusTone: 'success',
      detail: '本人確認が承認されています。マッチしたお相手とトークをご利用いただけます。',
      ctaLabel: '提出状況を見る',
      actionable: false,
      icon: IconShieldCheck,
    }
  }
  if (identifyStatus.value === IDENTIFY_STATUS.PENDING) {
    return {
      title: '本人確認を審査中です',
      sub: '承認後にトーク機能が自動で解放されます',
      statusLabel: '審査中',
      statusTone: 'warning',
      detail: '提出いただいた本人確認書類を確認しています。承認が完了すると、メッセージ送信が自動で解放されます。',
      ctaLabel: '提出状況を確認する',
      actionable: false,
      icon: IconClock,
    }
  }
  if (identifyStatus.value === IDENTIFY_STATUS.REJECTED) {
    return {
      title: '本人確認書類を再提出する',
      sub: '書類の再提出が必要です',
      statusLabel: '再提出',
      statusTone: 'danger',
      detail: '鮮明な書類画像を再提出いただくと、トーク機能とコーラルリングが解放されます。',
      ctaLabel: '本人確認書類を再提出する',
      actionable: true,
      icon: IconShieldCheck,
    }
  }
  return {
    title: '本人確認を済ませる',
    sub: 'トーク解放＆コーラルリングへ',
    statusLabel: '',
    statusTone: '',
    detail: '本人確認を完了すると、マッチ後のメッセージ送信が解放され、お相手への安心感が高まります。',
    ctaLabel: '本人確認書類を提出する',
    actionable: true,
    icon: IconShieldCheck,
  }
})

const singleTaskMeta = computed(() => {
  if (singleDone.value) {
    return {
      title: '独身証明書を提出する',
      sub: '承認済み（ゴールドリング達成条件）',
      statusLabel: '承認済み',
      statusTone: 'success',
      detail: '独身証明書が承認されています。お相手からの安心感・信頼度が高まります。',
      ctaLabel: '提出状況を確認する',
      actionable: false,
      icon: IconAward,
    }
  }
  if (singleStatus.value === IDENTIFY_STATUS.PENDING) {
    return {
      title: '独身証明書を審査中です',
      sub: '承認されるとゴールドリングが輝きます',
      statusLabel: '審査中',
      statusTone: 'warning',
      detail: '提出いただいた独身証明書を確認しています。承認されるとゴールド信頼リングが付与されます。',
      ctaLabel: '提出状況を確認する',
      actionable: false,
      icon: IconClock,
    }
  }
  if (singleStatus.value === IDENTIFY_STATUS.REJECTED) {
    return {
      title: '独身証明書を再提出する',
      sub: '鮮明な画像で再提出するとゴールドへ',
      statusLabel: '再提出',
      statusTone: 'danger',
      detail: '独身証明書の画像を再提出いただくと、ゴールド信頼リングがプロフィールに付与されます。',
      ctaLabel: '独身証明書を再提出する',
      actionable: true,
      icon: IconAward,
    }
  }
  return {
    title: '独身証明書でゴールドランクへ',
    sub: 'すべて揃うとゴールドリングが解放されます',
    statusLabel: 'ゴールド',
    statusTone: 'gold',
    detail: '基本プロフィール・LCIQ・本人確認に加えて独身証明書が承認されると、最高ランクのゴールドリングがプロフィールに輝きます。',
    ctaLabel: '独身証明書を提出する',
    actionable: true,
    icon: IconAward,
  }
})

const tasks = computed(() => [
  {
    key: 'profile',
    icon: IconUserEdit,
    title: '基本プロフィールを完成させる',
    sub: allFilled.value
      ? '入力済み（ネイビーリング達成）'
      : missingBasicLabels.value.length
        ? `未入力：${missingBasicLabels.value.join('・')}`
        : `あと ${missingTotal.value} 項目で完成`,
    statusLabel: '',
    statusTone: '',
    done: allFilled.value,
    actionable: !allFilled.value,
    detail: missingBasicLabels.value.length
      ? `未入力の基本項目（${missingBasicLabels.value.join('・')}）を入力すると、おすすめ命中率と信頼度が上がります。`
      : `あと ${missingTotal.value} 項目で完成です。プロフィールが充実しているほど、価値観の合うお相手と出会いやすくなります。`,
    ctaLabel: '基本プロフィールを入力する',
    to: { name: 'profile-edit', query: { tab: 'basic' } },
    useUnlockSheet: false,
  },
  {
    key: 'lciq',
    icon: IconChartBar,
    title: 'LCIQ診断を登録する',
    sub: lciqDone.value ? '登録済み' : '相性の見える化でおすすめ精度アップ',
    statusLabel: '',
    statusTone: '',
    done: lciqDone.value,
    actionable: !lciqDone.value,
    detail: '6つの恋愛力を分析して、あなたの恋愛偏差値を可視化。お相手との相性ガイドやおすすめ精度に役立ちます。',
    ctaLabel: 'LCIQ診断について見る',
    to: { name: 'h2lciq' },
    useUnlockSheet: false,
  },
  {
    key: 'verify',
    icon: verifyTaskMeta.value.icon,
    title: verifyTaskMeta.value.title,
    sub: verifyTaskMeta.value.sub,
    statusLabel: verifyTaskMeta.value.statusLabel,
    statusTone: verifyTaskMeta.value.statusTone,
    done: isVerified.value,
    actionable: verifyTaskMeta.value.actionable,
    detail: verifyTaskMeta.value.detail,
    ctaLabel: verifyTaskMeta.value.ctaLabel,
    to: { name: 'profile-edit', query: { tab: 'verify' }, hash: '#verification' },
    useUnlockSheet: true,
    unlockFeature: 'message',
  },
  {
    key: 'single',
    icon: singleTaskMeta.value.icon,
    title: singleTaskMeta.value.title,
    sub: singleTaskMeta.value.sub,
    statusLabel: singleTaskMeta.value.statusLabel,
    statusTone: singleTaskMeta.value.statusTone,
    done: singleDone.value,
    actionable: singleTaskMeta.value.actionable,
    detail: singleTaskMeta.value.detail,
    ctaLabel: singleTaskMeta.value.ctaLabel,
    to: { name: 'profile-edit', query: { tab: 'verify' }, hash: '#verification' },
    useUnlockSheet: false,
  },
  {
    key: 'plus',
    icon: IconHeartPlus,
    title: 'プラスプロフィールを書く',
    sub: plusFilled.value ? '入力済み' : '任意：価値観・結婚観を伝える（入力無料）',
    statusLabel: '',
    statusTone: '',
    optional: true,
    done: plusFilled.value,
    actionable: !plusFilled.value,
    detail: '「違った」と言いにくい結婚観や価値観を事前に共有でき、本当に合うお相手と出会いやすくなります。自分の入力・公開設定は無料です。',
    ctaLabel: 'プラスプロフィールを入力する',
    to: { name: 'profile-edit', query: { tab: 'plus' } },
    useUnlockSheet: false,
  },
  {
    key: 'standard',
    icon: IconCrown,
    title: 'スタンダードプランを確認する',
    sub: isStandard.value ? 'ご利用中' : '任意：2通目以降のメッセージを続ける',
    statusLabel: '',
    statusTone: '',
    optional: true,
    done: isStandard.value,
    actionable: !isStandard.value,
    detail: '本人確認の承認後、マッチしたお相手に2通目以降のメッセージを送ってやり取りを深められます。自動更新なしの買い切りプランです。',
    ctaLabel: 'プランを見る',
    to: { name: 'plan-checkout' },
    useUnlockSheet: false,
  },
])

const totalCount = computed(() => tasks.value.length)
const doneCount = computed(() => tasks.value.filter((t) => t.done).length)
const remainingCount = computed(() => totalCount.value - doneCount.value)
const coreRemainingCount = computed(() => tasks.value.filter((t) => !t.optional && !t.done).length)
const optionalRemainingCount = computed(() => tasks.value.filter((t) => t.optional && !t.done).length)
const isAllDone = computed(() => remainingCount.value === 0)
const percent = computed(() => Math.round((doneCount.value / totalCount.value) * 100))

// 次にやる1アクション（サーバー unlock.next_step とゴールドゴールに整合）
const nextActionTask = computed(() => {
  const serverKey = unlock.value.nextStep?.key
  if (serverKey === 'basic_profile') {
    const profTask = tasks.value.find((t) => t.key === 'profile' && !t.done)
    if (profTask) return profTask
  }
  if (serverKey === 'identify' || serverKey === 'identify_rejected') {
    const verifyTask = tasks.value.find((t) => t.key === 'verify' && !t.done)
    if (verifyTask) return verifyTask
  }
  const actionable = tasks.value.find((t) => !t.done && t.actionable)
  if (actionable) return actionable
  return tasks.value.find((t) => !t.done) || null
})

const progressHeading = computed(() => {
  if (isAllDone.value) return 'ゴールド達成・すべての設定が完了しています'
  if (isGold.value && coreRemainingCount.value === 0) {
    return optionalRemainingCount.value > 0
      ? `ゴールド達成済み（任意項目 あと${optionalRemainingCount.value}件）`
      : 'ゴールド達成済み'
  }
  if (isGold.value) return `ゴールド達成済み（残り${remainingCount.value}件）`
  if (!isVerified.value && identifyStatus.value === IDENTIFY_STATUS.PENDING) {
    return `本人確認を審査中（ゴールドまで残り${coreRemainingCount.value}ステップ）`
  }
  return `ゴールド達成まで あと${coreRemainingCount.value}ステップ`
})

const progressHint = computed(() => {
  const serverHint = props.me?.unlock?.trust_next_hint
  if (serverHint) return serverHint
  if (isGold.value) return 'すべての信頼ステップを完了しています。お相手に最高の安心感が伝わります。'
  return '入力・提出するほどおすすめ命中率と信頼度が上がり、アイコンのリングが育ちます。'
})

const progressBarStyle = computed(() => ({ width: `${percent.value}%` }))

const expanded = ref(false)
const detailSheetOpen = ref(false)
const selectedTask = ref(null)
const unlockSheetOpen = ref(false)
const unlockFeature = ref('message')

function toggleExpanded() {
  expanded.value = !expanded.value
}

function openTaskDetail(task) {
  if (task.done) return
  if (task.useUnlockSheet) {
    unlockFeature.value = task.unlockFeature || 'message'
    unlockSheetOpen.value = true
    return
  }
  selectedTask.value = task
  detailSheetOpen.value = true
}

function handleNextCta() {
  const task = nextActionTask.value
  if (!task) return
  if (task.useUnlockSheet && identifyStatus.value === IDENTIFY_STATUS.PENDING) {
    unlockFeature.value = task.unlockFeature || 'message'
    unlockSheetOpen.value = true
    return
  }
  router.push(task.to)
}

function goSelectedTask() {
  const to = selectedTask.value?.to
  detailSheetOpen.value = false
  if (to) router.push(to)
}
</script>

<template>
  <section
    class="pc-card"
    :class="{
      'is-complete': isAllDone,
      'is-gold': isGold,
    }"
    aria-label="信頼リングとステップ進捗"
  >
    <!-- 100% 完了時：静かで控えめな1行ステート -->
    <template v-if="isAllDone">
      <button
        type="button"
        class="pc-complete-row"
        :aria-expanded="expanded"
        @click="toggleExpanded"
      >
        <IconCircleCheckFilled :size="20" class="pc-complete-icon" aria-hidden="true" />
        <span class="pc-complete-text">{{ progressHeading }}</span>
        <span class="pc-complete-meta tabular-nums">{{ doneCount }}/{{ totalCount }}</span>
        <IconChevronDown
          :size="18"
          :stroke-width="1.75"
          class="pc-chevron"
          :class="{ 'is-open': expanded }"
          aria-hidden="true"
        />
      </button>
    </template>

    <!-- 統合カード：信頼リング3段階ロードマップ ＋ 8px進捗バー ＋ 次アクションCTA 1つ -->
    <template v-else>
      <div class="pc-head">
        <div class="pc-head-main">
          <div class="pc-title-row">
            <h2 class="pc-title">{{ progressHeading }}</h2>
            <span class="pc-percent tabular-nums">{{ percent }}%</span>
          </div>

          <div
            class="pc-bar"
            role="progressbar"
            :aria-valuenow="percent"
            aria-valuemin="0"
            aria-valuemax="100"
            :aria-label="`プロフィール進捗 ${percent}%`"
          >
            <div class="pc-bar-fill" :class="{ 'is-gold': isGold }" :style="progressBarStyle" />
          </div>
        </div>

        <button
          type="button"
          class="pc-toggle-btn"
          :aria-expanded="expanded"
          :aria-label="expanded ? 'ステップ一覧を閉じる' : 'ステップ一覧を開く'"
          @click="toggleExpanded"
        >
          <IconChevronDown
            :size="20"
            :stroke-width="1.75"
            class="pc-chevron"
            :class="{ 'is-open': expanded }"
            aria-hidden="true"
          />
        </button>
      </div>

      <p class="pc-hint">{{ progressHint }}</p>

      <!-- 3段階リング成長ロードマップ -->
      <ol class="pc-roadmap" aria-label="ゴールド達成までのステップ">
        <li
          v-for="step in trustSteps"
          :key="step.key"
          class="pc-roadmap-step"
          :class="[`is-${step.key}`, { 'is-done': step.done, 'is-active': step.active }]"
        >
          <span class="pc-roadmap-dot" aria-hidden="true">
            <IconCheck v-if="step.done" :size="12" :stroke-width="2.5" />
            <IconAward v-else-if="step.key === 'gold'" :size="12" :stroke-width="2" />
          </span>
          <span class="pc-roadmap-label">{{ step.label }}</span>
          <span class="pc-roadmap-ring">{{ step.ring }}</span>
        </li>
      </ol>

      <!-- 単一の次アクションCTA -->
      <div v-if="nextActionTask" class="pc-next">
        <button
          type="button"
          class="pc-next-cta"
          :class="{ 'is-tonal': !nextActionTask.actionable || Boolean(nextActionTask.optional) }"
          @click="handleNextCta"
        >
          <span>{{ nextActionTask.ctaLabel }}</span>
          <IconChevronRight :size="18" :stroke-width="2" aria-hidden="true" />
        </button>
      </div>
    </template>

    <!-- 全ステップ展開リスト -->
    <ul v-show="expanded" class="pc-list">
      <li v-for="t in tasks" :key="t.key" class="pc-list-li">
        <button
          type="button"
          class="pc-item"
          :class="{ 'is-done': t.done }"
          :disabled="t.done"
          @click="openTaskDetail(t)"
        >
          <span
            class="pc-item-icon"
            :class="{
              'is-done': t.done,
              'is-warning': !t.done && t.statusTone === 'warning',
              'is-danger': !t.done && t.statusTone === 'danger',
              'is-gold': !t.done && t.statusTone === 'gold',
            }"
            aria-hidden="true"
          >
            <IconCheck v-if="t.done" :size="16" :stroke-width="2.25" />
            <component :is="t.icon" v-else :size="18" :stroke-width="1.75" />
          </span>

          <span class="pc-item-body">
            <span class="pc-item-title-line">
              <span class="pc-item-title">{{ t.title }}</span>
              <span
                v-if="t.statusLabel && !t.done"
                class="pc-status-pill"
                :class="`pc-status-pill--${t.statusTone}`"
              >
                {{ t.statusLabel }}
              </span>
            </span>
            <span class="pc-item-sub">{{ t.sub }}</span>
          </span>

          <IconChevronRight
            v-if="!t.done"
            :size="18"
            :stroke-width="1.75"
            class="pc-item-chevron"
            aria-hidden="true"
          />
        </button>
      </li>
    </ul>

    <!-- 詳細ボトムシート（プロフィール・LCIQ・独身証明・プラス・プラン用） -->
    <BottomSheet
      v-model="detailSheetOpen"
      :title="selectedTask?.title || ''"
      close-label="詳細を閉じる"
    >
      <div v-if="selectedTask" class="pc-sheet">
        <div
          class="pc-sheet-icon"
          :class="{ 'is-gold': selectedTask.statusTone === 'gold' }"
          aria-hidden="true"
        >
          <component :is="selectedTask.icon" :size="28" :stroke-width="1.75" />
        </div>
        <p class="pc-sheet-desc">{{ selectedTask.detail }}</p>
        <div class="pc-sheet-actions">
          <button type="button" class="pc-sheet-cta" @click="goSelectedTask">
            {{ selectedTask.ctaLabel }}
          </button>
          <button type="button" class="pc-sheet-later" @click="detailSheetOpen = false">
            あとで
          </button>
        </div>
      </div>
    </BottomSheet>

    <!-- 本人確認アンロック案内ボトムシート -->
    <UnlockSheet
      v-model="unlockSheetOpen"
      :me="props.me"
      :verifications="props.verifications"
      :feature="unlockFeature"
    />
  </section>
</template>

<style scoped>
.pc-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-card);
  padding: var(--space-4);
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}

.pc-card.is-gold {
  border-color: var(--trust-gold-border);
}

.pc-card.is-complete {
  padding: var(--space-2) var(--space-3);
  gap: var(--space-2);
}

/* ── 完了時の控えめな1行ステート ── */
.pc-complete-row {
  width: 100%;
  min-height: var(--tap-min);
  padding: var(--space-2) var(--space-1);
  border: 0;
  background: transparent;
  display: flex;
  align-items: center;
  gap: var(--space-2);
  text-align: left;
  color: var(--text-secondary);
  user-select: none;
}

.pc-complete-icon {
  color: var(--status-success);
  flex-shrink: 0;
}

.pc-complete-text {
  flex: 1 1 auto;
  min-width: 0;
  font-size: var(--text-md);
  font-weight: 600;
  color: var(--text-primary);
}

.pc-complete-meta {
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--text-muted);
}

/* ── 進捗ヘッダー＋8pxバー ── */
.pc-head {
  display: flex;
  align-items: center;
  gap: var(--space-2);
}

.pc-head-main {
  flex: 1 1 auto;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.pc-title-row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: var(--space-2);
}

.pc-title {
  margin: 0;
  font-size: var(--text-md);
  font-weight: 700;
  line-height: 1.4;
  color: var(--text-primary);
}

.pc-percent {
  font-size: var(--text-sm);
  font-weight: 700;
  color: var(--brand-primary);
  flex-shrink: 0;
}

.pc-bar {
  width: 100%;
  height: 8px;
  border-radius: var(--radius-pill);
  background: var(--border-subtle);
  overflow: hidden;
}

.pc-bar-fill {
  height: 100%;
  border-radius: var(--radius-pill);
  background: var(--brand-primary);
  transition: width var(--dur-base) var(--ease-standard);
}

.pc-bar-fill.is-gold {
  background: var(--trust-gold-ring);
}

.pc-hint {
  margin: 0;
  font-size: var(--text-xs);
  line-height: 1.55;
  color: var(--text-secondary);
}

/* ── 3段階リング成長ロードマップ ── */
.pc-roadmap {
  list-style: none;
  margin: 0;
  padding: var(--space-3) var(--space-2);
  border-radius: var(--radius-sm);
  background: var(--bg-subtle);
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--space-2);
}

.pc-roadmap-step {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 2px;
}

.pc-roadmap-dot {
  width: 24px;
  height: 24px;
  border-radius: var(--radius-pill);
  background: var(--bg-surface);
  border: 2px solid var(--trust-none-ring);
  color: var(--text-muted);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 2px;
}

.pc-roadmap-step.is-navy.is-done .pc-roadmap-dot,
.pc-roadmap-step.is-navy.is-active .pc-roadmap-dot {
  border-color: var(--trust-navy-ring);
}

.pc-roadmap-step.is-navy.is-done .pc-roadmap-dot {
  background: var(--trust-navy-ring);
  color: var(--text-inverse);
}

.pc-roadmap-step.is-coral.is-done .pc-roadmap-dot,
.pc-roadmap-step.is-coral.is-active .pc-roadmap-dot {
  border-color: var(--brand-accent-strong);
}

.pc-roadmap-step.is-coral.is-done .pc-roadmap-dot {
  background: var(--brand-accent-strong);
  color: var(--text-inverse);
}

.pc-roadmap-step.is-gold .pc-roadmap-dot {
  border-color: var(--trust-gold-border);
  color: var(--trust-gold-text);
}

.pc-roadmap-step.is-gold.is-done .pc-roadmap-dot {
  background: var(--trust-gold-ring);
  border-color: var(--trust-gold-solid);
  color: var(--trust-gold-text);
}

.pc-roadmap-label {
  font-size: var(--text-xs);
  font-weight: 600;
  line-height: 1.3;
  color: var(--text-primary);
}

.pc-roadmap-ring {
  font-size: var(--text-xs);
  line-height: 1.2;
  color: var(--text-muted);
}

.pc-roadmap-step.is-gold .pc-roadmap-ring {
  color: var(--trust-gold-text);
  font-weight: 600;
}

.pc-toggle-btn {
  width: var(--tap-min);
  height: var(--tap-min);
  margin-right: calc(var(--space-2) * -1);
  border: 0;
  border-radius: var(--radius-pill);
  background: transparent;
  color: var(--text-muted);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  transition: background-color var(--dur-fast) var(--ease-standard),
              color var(--dur-fast) var(--ease-standard);
}

.pc-toggle-btn:hover {
  background: var(--bg-subtle);
  color: var(--text-primary);
}

.pc-chevron {
  transition: transform var(--dur-base) var(--ease-standard);
}

.pc-chevron.is-open {
  transform: rotate(180deg);
}

/* ── 単一の次アクションCTA ── */
.pc-next {
  display: flex;
  flex-direction: column;
}

.pc-next-cta {
  width: 100%;
  min-height: var(--cta-h);
  padding: var(--space-3) var(--space-4);
  border: 0;
  border-radius: var(--radius-pill);
  background: var(--brand-primary);
  color: var(--text-inverse);
  font-size: var(--text-md);
  font-weight: 600;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-1);
  user-select: none;
  transition: background-color var(--dur-fast) var(--ease-standard);
}

.pc-next-cta:hover {
  background: var(--brand-primary-hover);
}

.pc-next-cta.is-tonal {
  background: var(--brand-primary-soft);
  color: var(--brand-primary);
}

.pc-next-cta.is-tonal:hover {
  background: var(--bg-tint);
}

/* ── 展開リスト ── */
.pc-list {
  list-style: none;
  margin: var(--space-1) 0 0;
  padding: 0;
  border-top: 1px solid var(--border-subtle);
}

.pc-list-li + .pc-list-li {
  border-top: 1px solid var(--border-subtle);
}

.pc-item {
  width: 100%;
  min-height: 56px;
  padding: var(--space-3) var(--space-1);
  border: 0;
  background: transparent;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  text-align: left;
  transition: background-color var(--dur-fast) var(--ease-standard);
}

.pc-item:hover:not(:disabled) {
  background: var(--bg-subtle);
}

.pc-item.is-done {
  cursor: default;
}

.pc-item-icon {
  width: 36px;
  height: 36px;
  border-radius: var(--radius-pill);
  background: var(--bg-subtle);
  color: var(--text-secondary);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.pc-item-icon.is-done {
  background: var(--status-success-soft);
  color: var(--status-success);
}

.pc-item-icon.is-warning {
  background: var(--status-warning-soft);
  color: var(--status-warning);
}

.pc-item-icon.is-danger {
  background: var(--status-danger-soft);
  color: var(--status-danger);
}

.pc-item-icon.is-gold {
  background: var(--trust-gold-soft);
  color: var(--trust-gold-text);
}

.pc-item-body {
  flex: 1 1 auto;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.pc-item-title-line {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-2);
}

.pc-item-title {
  font-size: var(--text-md);
  font-weight: 600;
  line-height: 1.35;
  color: var(--text-primary);
}

.pc-item.is-done .pc-item-title {
  color: var(--text-muted);
  font-weight: 500;
}

.pc-item-sub {
  font-size: var(--text-sm);
  line-height: 1.35;
  color: var(--text-secondary);
}

.pc-item.is-done .pc-item-sub {
  color: var(--text-muted);
}

.pc-status-pill {
  padding: 2px var(--space-2);
  border-radius: var(--radius-pill);
  font-size: var(--text-xs);
  font-weight: 600;
  line-height: 1.25;
}

.pc-status-pill--warning {
  background: var(--status-warning-soft);
  color: var(--status-warning);
}

.pc-status-pill--danger {
  background: var(--status-danger-soft);
  color: var(--status-danger);
}

.pc-status-pill--gold {
  background: var(--trust-gold-soft);
  border: 1px solid var(--trust-gold-border);
  color: var(--trust-gold-text);
}

.pc-item-chevron {
  color: var(--text-muted);
  flex-shrink: 0;
}

/* ── 詳細ボトムシート内コンテンツ ── */
.pc-sheet {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  padding-top: var(--space-2);
}

.pc-sheet-icon {
  width: 56px;
  height: 56px;
  border-radius: var(--radius-pill);
  background: var(--brand-primary-soft);
  color: var(--brand-primary);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  margin-bottom: var(--space-3);
}

.pc-sheet-icon.is-gold {
  background: var(--trust-gold-soft);
  color: var(--trust-gold-text);
}

.pc-sheet-desc {
  margin: 0;
  font-size: var(--text-md);
  line-height: 1.65;
  color: var(--text-secondary);
}

.pc-sheet-actions {
  width: 100%;
  margin-top: var(--space-6);
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.pc-sheet-cta {
  width: 100%;
  min-height: var(--cta-h);
  padding: var(--space-3) var(--space-4);
  border: 0;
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

.pc-sheet-cta:hover {
  background: var(--brand-primary-hover);
}

.pc-sheet-later {
  width: 100%;
  min-height: var(--tap-min);
  padding: var(--space-2) var(--space-4);
  border: 0;
  border-radius: var(--radius-pill);
  background: transparent;
  color: var(--text-secondary);
  font-size: var(--text-md);
  font-weight: 500;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  user-select: none;
}

.pc-sheet-later:hover {
  background: var(--bg-subtle);
  color: var(--text-primary);
}
</style>
