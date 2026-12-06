<!-- frontend/src/views/RequiredQuestions.vue -->
<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import {
  IconArrowLeft,
  IconCheck,
  IconCircleCheckFilled,
  IconLoader2,
} from '@tabler/icons-vue'
import { fetchProfileFields, fetchMyCustomFields, updateMyCustomFields } from '@/api'
import StateFeedback from '@/components/StateFeedback.vue'

const REQUIRED_KEYS = [
  'aftermatch',
  'meet_timing',
  'date_frequency',
  'communication_speed',
  'smoking',
  'love_language',
]

const router = useRouter()

const fields = ref([])
const vals = ref({})
const savedValues = {}
const loading = ref(true)
const loadError = ref('')
const savingMap = ref({})
const savedNotice = ref({})
const err = ref('')
const noticeTimers = {}

const toChoices = (v) =>
  Array.isArray(v) ? v : (v || '').split('\n').filter((s) => s.trim())
const listify = (d) => (Array.isArray(d) ? d : (d?.results || d?.items || []))

const anySaving = computed(() => Object.values(savingMap.value).some(Boolean))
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
    fields.value = all
      .filter((f) => f.category === 'normal' && REQUIRED_KEYS.includes(f.field_key))
      .sort((a, b) => REQUIRED_KEYS.indexOf(a.field_key) - REQUIRED_KEYS.indexOf(b.field_key))

    const customVals = custom?.values || {}
    for (const key of REQUIRED_KEYS) {
      savedValues[key] = customVals[key] ?? ''
      vals.value[key] = savedValues[key]
    }
  } catch {
    loadError.value = '質問を読み込めませんでした。通信状態を確認して再度お試しください。'
  } finally {
    loading.value = false
  }
}

onMounted(load)

async function onSelect(fieldKey) {
  savingMap.value = { ...savingMap.value, [fieldKey]: true }
  err.value = ''
  const answer = vals.value[fieldKey]
  try {
    await updateMyCustomFields({ [fieldKey]: answer })
    savedValues[fieldKey] = answer
    flashSaved(fieldKey)
  } catch {
    vals.value[fieldKey] = savedValues[fieldKey]
    err.value = '回答を保存できませんでした。もう一度選択してください。'
  } finally {
    savingMap.value = { ...savingMap.value, [fieldKey]: false }
  }
}

function goNext() {
  if (!allAnswered.value || anySaving.value) return
  router.push('/mypage')
}

function skip() {
  router.push('/mypage')
}
</script>

<template>
  <div class="ob-page">
    <header class="ob-topbar ob-topbar--stacked">
      <div class="ob-topbar__row">
        <button type="button" class="ob-icon-btn" aria-label="マイページへ戻る" @click="skip">
          <IconArrowLeft :size="22" :stroke-width="1.75" aria-hidden="true" />
        </button>
        <h1 class="ob-topbar__title">おすすめ用プロフィール</h1>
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
        :aria-label="`おすすめ用プロフィールの回答進捗 ${answeredCount} / ${fields.length}`"
      >
        <div class="ob-progress-fill" :style="{ width: `${progressPercent}%` }" />
      </div>
    </header>

    <div class="ob-body">
      <div class="ob-intro">
        <p class="ob-lead">
          回答するとおすすめの精度が高まります。選択するだけで自動保存され、あとからいつでも変更できます。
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

        <StateFeedback
          v-if="fields.length === 0"
          state="empty"
          title="質問が見つかりませんでした"
        />

        <div v-else class="q-list">
          <section v-for="(f, idx) in fields" :key="f.field_key" class="q-card-static">
            <div class="q-card-static__head">
              <div class="q-card-static__title-group">
                <span class="q-card-static__num tabular-nums">Q{{ idx + 1 }}</span>
                <span class="q-item__label">{{ f.field_label }}</span>
              </div>

              <span v-if="savingMap[f.field_key]" class="q-save-status q-save-status--saving" role="status">
                <IconLoader2 :size="13" :stroke-width="2" class="ob-spin" aria-hidden="true" />
                <span>保存中…</span>
              </span>
              <span v-else-if="savedNotice[f.field_key]" class="q-save-status q-save-status--saved" role="status">
                <IconCheck :size="13" :stroke-width="2.5" aria-hidden="true" />
                <span>保存しました</span>
              </span>
              <IconCircleCheckFilled
                v-else-if="vals[f.field_key]"
                :size="18"
                class="q-card-static__done"
                aria-hidden="true"
              />
            </div>

            <div class="q-choices q-choices--cards" role="radiogroup" :aria-label="f.field_label">
              <label
                v-for="(c, i) in toChoices(f.choices)"
                :key="c"
                :for="`req-${f.field_key}-${i}`"
                class="q-choice-card"
                :class="{
                  'is-selected': vals[f.field_key] === c,
                  'is-disabled': Boolean(savingMap[f.field_key]),
                }"
              >
                <input
                  :id="`req-${f.field_key}-${i}`"
                  v-model="vals[f.field_key]"
                  type="radio"
                  :name="`req-${f.field_key}`"
                  :value="c"
                  class="visually-hidden"
                  :disabled="Boolean(savingMap[f.field_key])"
                  @change="onSelect(f.field_key)"
                />
                <span class="q-choice-card__label">{{ c }}</span>
                <span class="q-choice-card__check" aria-hidden="true">
                  <IconCheck v-if="vals[f.field_key] === c" :size="15" :stroke-width="2.5" />
                </span>
              </label>
            </div>
          </section>
        </div>

        <div class="ob-actions">
          <button
            type="button"
            class="ob-btn-primary"
            :disabled="!allAnswered || anySaving"
            @click="goNext"
          >
            マイページへ進む
          </button>
          <button type="button" class="ob-btn-ghost" :disabled="anySaving" @click="skip">
            スキップしてマイページへ
          </button>
        </div>
      </template>
    </div>
  </div>
</template>
