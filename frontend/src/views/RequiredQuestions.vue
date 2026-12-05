<!-- frontend/src/views/RequiredQuestions.vue -->
<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { IconArrowLeft, IconCircleCheckFilled } from '@tabler/icons-vue'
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
const saving = ref(false)
const err = ref('')

const toChoices = (v) =>
  Array.isArray(v) ? v : (v || '').split('\n').filter((s) => s.trim())
const listify = (d) => (Array.isArray(d) ? d : (d?.results || d?.items || []))

const answeredCount = computed(
  () => fields.value.filter((f) => Boolean(vals.value[f.field_key])).length
)
const allAnswered = computed(
  () => fields.value.length > 0 && answeredCount.value === fields.value.length
)
const progressPercent = computed(() => {
  if (!fields.value.length) return 0
  return Math.round((answeredCount.value / fields.value.length) * 100)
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
  saving.value = true
  err.value = ''
  const answer = vals.value[fieldKey]
  try {
    await updateMyCustomFields({ [fieldKey]: answer })
    savedValues[fieldKey] = answer
  } catch {
    vals.value[fieldKey] = savedValues[fieldKey]
    err.value = '回答を保存できませんでした。もう一度選択してください。'
  } finally {
    saving.value = false
  }
}

function goNext() {
  if (!allAnswered.value || saving.value) return
  router.push('/mypage')
}

function skip() {
  router.push('/mypage')
}
</script>

<template>
  <div class="ob-page">
    <header class="ob-topbar">
      <button type="button" class="ob-icon-btn" aria-label="マイページへ戻る" @click="skip">
        <IconArrowLeft :size="22" :stroke-width="1.75" aria-hidden="true" />
      </button>
      <h1 class="ob-topbar__title">おすすめ用プロフィール</h1>
      <span v-if="fields.length" class="ob-topbar__badge tabular-nums">
        {{ answeredCount }} / {{ fields.length }}
      </span>
      <span v-else class="ob-topbar__spacer" aria-hidden="true" />
    </header>

    <div class="ob-body">
      <div class="ob-intro">
        <p class="ob-lead">
          回答するとおすすめの精度が高まります。あとからいつでも変更できます。
        </p>
        <div
          v-if="fields.length"
          class="ob-progress-track"
          role="progressbar"
          :aria-valuenow="answeredCount"
          :aria-valuemin="0"
          :aria-valuemax="fields.length"
        >
          <div class="ob-progress-fill" :style="{ width: `${progressPercent}%` }" />
        </div>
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
          <section v-for="f in fields" :key="f.field_key" class="q-card-static">
            <div class="q-card-static__head">
              <span class="q-item__label">{{ f.field_label }}</span>
              <IconCircleCheckFilled
                v-if="vals[f.field_key]"
                :size="18"
                class="q-card-static__done"
                aria-hidden="true"
              />
            </div>

            <div class="q-choices" role="radiogroup" :aria-label="f.field_label">
              <label
                v-for="(c, i) in toChoices(f.choices)"
                :key="c"
                :for="`req-${f.field_key}-${i}`"
                class="ob-option"
                :class="{
                  'is-selected': vals[f.field_key] === c,
                  'is-disabled': saving,
                }"
              >
                <input
                  :id="`req-${f.field_key}-${i}`"
                  v-model="vals[f.field_key]"
                  type="radio"
                  :name="`req-${f.field_key}`"
                  :value="c"
                  class="visually-hidden"
                  :disabled="saving"
                  @change="onSelect(f.field_key)"
                />
                <span>{{ c }}</span>
              </label>
            </div>
          </section>
        </div>

        <div class="ob-actions">
          <button
            type="button"
            class="ob-btn-primary"
            :disabled="!allAnswered || saving"
            @click="goNext"
          >
            マイページへ進む
          </button>
          <button type="button" class="ob-btn-ghost" :disabled="saving" @click="skip">
            スキップしてマイページへ
          </button>
        </div>
      </template>
    </div>
  </div>
</template>
