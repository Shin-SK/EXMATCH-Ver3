<!-- frontend/src/views/Questions.vue -->
<script setup>
import { ref, computed, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import {
  IconArrowLeft,
  IconCheck,
  IconChevronDown,
  IconChevronRight,
  IconCircleCheckFilled,
  IconLoader2,
} from '@tabler/icons-vue'
import { fetchProfileFields, fetchMyCustomFields, updateMyCustomFields } from '@/api'
import StateFeedback from '@/components/StateFeedback.vue'

const router = useRouter()

const fields = ref([])
const plusFields = ref([])
const vals = ref({})
const savedValues = {}
const loading = ref(true)
const loadError = ref('')
const saving = ref({})
const savedNotice = ref({})
const err = ref('')
const openKey = ref(null)
const itemRefs = ref({})
const noticeTimers = {}

const toChoices = (v) =>
  Array.isArray(v) ? v : (v || '').split('\n').filter((s) => s.trim())
const listify = (d) => (Array.isArray(d) ? d : (d?.results || d?.items || []))

const answeredCount = computed(
  () => fields.value.filter((f) => Boolean(vals.value[f.field_key])).length,
)
const allAnswered = computed(
  () => fields.value.length > 0 && answeredCount.value === fields.value.length,
)
const progressPercent = computed(() => {
  if (!fields.value.length) return 0
  return Math.round((answeredCount.value / fields.value.length) * 100)
})

function flashSaved(fieldKey) {
  if (noticeTimers[fieldKey]) clearTimeout(noticeTimers[fieldKey])
  savedNotice.value = { ...savedNotice.value, [fieldKey]: true }
  noticeTimers[fieldKey] = setTimeout(() => {
    const next = { ...savedNotice.value }
    delete next[fieldKey]
    savedNotice.value = next
    delete noticeTimers[fieldKey]
  }, 1800)
}

onBeforeUnmount(() => {
  for (const key of Object.keys(noticeTimers)) {
    clearTimeout(noticeTimers[key])
  }
})

async function load() {
  loading.value = true
  loadError.value = ''
  err.value = ''
  try {
    const [defs, custom] = await Promise.all([
      fetchProfileFields(),
      fetchMyCustomFields(),
    ])
    const all = listify(defs)
    fields.value = all.filter((f) => f.category === 'normal')
    plusFields.value = all.filter((f) => f.category === 'plus')

    const customVals = custom?.values || {}
    for (const f of all) {
      savedValues[f.field_key] = customVals[f.field_key] ?? ''
      vals.value[f.field_key] = savedValues[f.field_key]
    }

    const firstUnanswered = fields.value.find((f) => !vals.value[f.field_key])
    openKey.value = firstUnanswered
      ? firstUnanswered.field_key
      : (fields.value[0]?.field_key ?? null)
  } catch {
    loadError.value = '質問を読み込めませんでした。通信状態を確認して再度お試しください。'
  } finally {
    loading.value = false
  }
}

onMounted(load)

function setItemRef(el, key) {
  if (el) itemRefs.value[key] = el
}

function toggleOpen(key) {
  openKey.value = openKey.value === key ? null : key
}

function goBack() {
  if (window.history.length > 1) {
    router.back()
  } else {
    router.push({ name: 'mypage' })
  }
}

function goToPlusProfile() {
  router.push({ name: 'profile-edit', query: { tab: 'plus' } })
}

async function onSelect(fieldKey) {
  saving.value = { ...saving.value, [fieldKey]: true }
  err.value = ''

  const answer = vals.value[fieldKey]
  try {
    await updateMyCustomFields({ [fieldKey]: answer })
    savedValues[fieldKey] = answer
    flashSaved(fieldKey)

    const currentIndex = fields.value.findIndex((f) => f.field_key === fieldKey)
    const nextField = fields.value[currentIndex + 1]
    if (nextField && openKey.value === fieldKey) {
      openKey.value = nextField.field_key
      await nextTick()
      itemRefs.value[nextField.field_key]?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    }
  } catch {
    vals.value[fieldKey] = savedValues[fieldKey]
    err.value = '回答を保存できませんでした。もう一度選択してください。'
  } finally {
    saving.value = { ...saving.value, [fieldKey]: false }
  }
}
</script>

<template>
  <div class="ob-page">
    <header class="ob-topbar ob-topbar--stacked">
      <div class="ob-topbar__row">
        <button type="button" class="ob-icon-btn" aria-label="戻る" @click="goBack">
          <IconArrowLeft :size="22" :stroke-width="1.75" aria-hidden="true" />
        </button>
        <h1 class="ob-topbar__title">価値観診断</h1>
        <span
          v-if="fields.length"
          class="ob-topbar__badge tabular-nums"
          :class="{ 'is-complete': allAnswered }"
        >
          {{ answeredCount }} / {{ fields.length }} 回答済み
        </span>
        <span v-else class="ob-topbar__spacer" aria-hidden="true" />
      </div>

      <div
        v-if="fields.length"
        class="ob-topbar__progress"
        role="progressbar"
        :aria-valuenow="answeredCount"
        :aria-valuemin="0"
        :aria-valuemax="fields.length"
        :aria-label="`価値観診断の回答進捗 ${answeredCount} / ${fields.length}`"
      >
        <div class="ob-progress-fill" :style="{ width: `${progressPercent}%` }" />
      </div>
    </header>

    <div class="ob-body">
      <div class="ob-intro">
        <p class="ob-lead">
          回答が増えるほど、価値観の近いお相手をおすすめしやすくなります。選ぶだけで自動保存されます。
        </p>
      </div>

      <StateFeedback
        v-if="loading"
        state="loading"
        variant="skeleton-list"
        :skeleton-count="4"
        title="質問を読み込み中…"
      />

      <StateFeedback
        v-else-if="loadError"
        state="error"
        title="質問を読み込めませんでした"
        :message="loadError"
        action-label="再試行する"
        @retry="load"
      />

      <template v-else>
        <p v-if="err" class="ob-error" role="alert">{{ err }}</p>

        <div v-if="allAnswered" class="q-complete-banner" role="status">
          <IconCircleCheckFilled :size="20" class="q-complete-banner__icon" aria-hidden="true" />
          <div class="q-complete-banner__text">
            すべての質問に回答済みです。いつでも選び直せます。
          </div>
        </div>

        <StateFeedback
          v-if="fields.length === 0"
          state="empty"
          title="質問が見つかりませんでした"
          message="現在回答できる価値観の質問がありません。"
        />

        <!-- normalカテゴリ -->
        <div v-else class="q-list">
          <section
            v-for="(f, idx) in fields"
            :key="f.field_key"
            :ref="(el) => setItemRef(el, f.field_key)"
            class="q-item"
            :class="{
              'is-open': openKey === f.field_key,
              'is-answered': Boolean(vals[f.field_key]),
            }"
          >
            <button
              type="button"
              class="q-item__trigger"
              :aria-expanded="openKey === f.field_key"
              @click="toggleOpen(f.field_key)"
            >
              <span class="q-item__num tabular-nums" aria-hidden="true">
                <IconCheck v-if="vals[f.field_key]" :size="14" :stroke-width="2.5" />
                <template v-else>{{ idx + 1 }}</template>
              </span>

              <span class="q-item__head">
                <span class="q-item__label">{{ f.field_label }}</span>
                <span class="q-item__meta-row">
                  <span v-if="vals[f.field_key]" class="q-item__answer">{{ vals[f.field_key] }}</span>
                  <span v-else class="q-item__unanswered">未回答</span>

                  <span v-if="saving[f.field_key]" class="q-save-status q-save-status--saving" role="status">
                    <IconLoader2 :size="13" :stroke-width="2" class="ob-spin" aria-hidden="true" />
                    <span>保存中…</span>
                  </span>
                  <span v-else-if="savedNotice[f.field_key]" class="q-save-status q-save-status--saved" role="status">
                    <IconCheck :size="13" :stroke-width="2.5" aria-hidden="true" />
                    <span>保存しました</span>
                  </span>
                </span>
              </span>

              <IconChevronDown
                :size="20"
                :stroke-width="1.75"
                class="q-item__chevron"
                :class="{ 'is-open': openKey === f.field_key }"
                aria-hidden="true"
              />
            </button>

            <div v-show="openKey === f.field_key" class="q-item__body">
              <div class="q-choices q-choices--cards" role="radiogroup" :aria-label="f.field_label">
                <label
                  v-for="(c, i) in toChoices(f.choices)"
                  :key="c"
                  :for="`q-${f.field_key}-${i}`"
                  class="q-choice-card"
                  :class="{
                    'is-selected': vals[f.field_key] === c,
                    'is-disabled': Boolean(saving[f.field_key]),
                  }"
                >
                  <input
                    :id="`q-${f.field_key}-${i}`"
                    v-model="vals[f.field_key]"
                    type="radio"
                    :name="`q-${f.field_key}`"
                    :value="c"
                    class="visually-hidden"
                    :disabled="Boolean(saving[f.field_key])"
                    @change="onSelect(f.field_key)"
                  />
                  <span class="q-choice-card__label">{{ c }}</span>
                  <span class="q-choice-card__check" aria-hidden="true">
                    <IconCheck v-if="vals[f.field_key] === c" :size="15" :stroke-width="2.5" />
                  </span>
                </label>
              </div>
            </div>
          </section>
        </div>

        <!-- plusカテゴリ（自分の入力・公開設定は無料） -->
        <template v-if="plusFields.length">
          <div class="ob-intro">
            <p class="q-section-label">プラスプロフィール項目</p>
            <p class="ob-hint">
              ご自身の入力・公開設定は無料です。お相手のプラスプロフィール閲覧には、双方の本人確認・マッチ成立・相手の公開同意・プラスプロフィールオプションが必要です。
            </p>
          </div>
          <div class="q-list">
            <button
              v-for="f in plusFields"
              :key="f.field_key"
              type="button"
              class="q-locked-item"
              @click="goToPlusProfile"
            >
              <span class="q-locked-item__label">{{ f.field_label }}</span>
              <span class="q-locked-item__pill">
                <span>無料で入力・設定</span>
                <IconChevronRight :size="14" :stroke-width="2" aria-hidden="true" />
              </span>
            </button>
          </div>
        </template>
      </template>
    </div>
  </div>
</template>
