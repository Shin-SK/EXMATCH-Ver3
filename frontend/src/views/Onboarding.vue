<!-- frontend/src/views/Onboarding.vue -->
<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import {
  IconArrowLeft,
  IconCameraPlus,
  IconCheck,
  IconCircleCheck,
  IconSparkles,
} from '@tabler/icons-vue'
import { useUser } from '@/stores/useUser'
import { GENDER_OPTIONS, SEXUAL_PREF_OPTIONS } from '@/plugins/choices'
import { api, extractApiError } from '@/api'
import ImageCropModal from '@/components/ImageCropModal.vue'
import StateFeedback from '@/components/StateFeedback.vue'

const router = useRouter()
const userStore = useUser()

const BLOODS = ['A', 'B', 'O', 'AB']
const TOTAL_STEPS = 5
const step = ref(1)

const me = ref(null)
const initialLoading = ref(true)
const loadError = ref('')

const form = ref({
  nickname: '',
  blood_type: 'A',
  gender: '',
  sexual_object_pref: '',
  date_of_birth: '',
  main_area: '渋谷',
  lciq_score: '',
})

// 誕生日：年/月/日に分けて入力
const dob = ref({ y: '1995', m: '1', d: '1' })

watch(
  dob,
  (v) => {
    const y = String(v.y || '').padStart(4, '0')
    const m = String(v.m || '').padStart(2, '0')
    const d = String(v.d || '').padStart(2, '0')
    if (v.y && v.m && v.d) {
      form.value.date_of_birth = `${y}-${m}-${d}`
    } else {
      form.value.date_of_birth = ''
    }
  },
  { deep: true },
)

const sending = ref(false)
const err = ref('')

// プロフィール写真 Crop
const avatarFile = ref(null)
const showAvatarCrop = ref(false)

// LCIQ画像 Crop
const lciqFile = ref(null)
const showLciqCrop = ref(false)

async function reloadMe() {
  loadError.value = ''
  try {
    await userStore.fetchMe()
    me.value = userStore.me
    if (me.value?.nickname) form.value.nickname = me.value.nickname
    if (me.value?.blood_type) form.value.blood_type = me.value.blood_type
    if (me.value?.gender) form.value.gender = me.value.gender
    if (me.value?.sexual_object_pref) form.value.sexual_object_pref = me.value.sexual_object_pref
    if (me.value?.date_of_birth) {
      form.value.date_of_birth = me.value.date_of_birth
      const [y, m, d] = me.value.date_of_birth.split('-')
      dob.value = { y: String(Number(y)), m: String(Number(m)), d: String(Number(d)) }
    }
    if (me.value?.main_area) form.value.main_area = me.value.main_area
    if (me.value?.lciq_score != null) form.value.lciq_score = me.value.lciq_score
  } catch {
    loadError.value = '初期設定の情報を読み込めませんでした。通信環境をご確認のうえ再度お試しください。'
  } finally {
    initialLoading.value = false
  }
}

onMounted(reloadMe)

const step1Valid = computed(
  () => Boolean(form.value.nickname?.trim()) && Boolean(form.value.sexual_object_pref),
)

const canNext = computed(() => {
  if (step.value === 1) return step1Valid.value && !sending.value
  return !sending.value
})

async function next() {
  if (!canNext.value) return
  if (step.value === 1) {
    await saveProgress()
    if (err.value) return
  }
  err.value = ''
  step.value = Math.min(TOTAL_STEPS, step.value + 1)
}

function back() {
  err.value = ''
  step.value = Math.max(1, step.value - 1)
}

async function saveProgress() {
  sending.value = true
  err.value = ''
  try {
    const f = form.value
    const payload = {}
    if (f.nickname?.trim()) payload.nickname = f.nickname.trim()
    if (f.blood_type) payload.blood_type = f.blood_type
    if (f.gender) payload.gender = f.gender
    if (f.sexual_object_pref) payload.sexual_object_pref = f.sexual_object_pref
    if (f.date_of_birth) payload.date_of_birth = f.date_of_birth
    if (f.main_area?.trim()) payload.main_area = f.main_area.trim()
    if (f.lciq_score !== '' && f.lciq_score !== null) {
      payload.lciq_score = Number(f.lciq_score)
    }
    if (Object.keys(payload).length > 0) {
      const updated = await userStore.patchMe(payload)
      me.value = updated
    }
  } catch (e) {
    err.value = extractApiError(e, '保存に失敗しました。入力内容をご確認ください。')
  } finally {
    sending.value = false
  }
}

function onAvatarChange(e) {
  const file = e.target.files?.[0]
  e.target.value = ''
  if (!file) return
  avatarFile.value = file
  showAvatarCrop.value = true
}

async function onAvatarCropConfirm(croppedFile) {
  showAvatarCrop.value = false
  avatarFile.value = null
  sending.value = true
  err.value = ''
  try {
    const fd = new FormData()
    fd.append('image', croppedFile, 'profile.jpg')
    const { data } = await api.post('me/avatar/', fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    userStore.setMe(data)
    me.value = data
  } catch (e) {
    err.value = extractApiError(e, '画像のアップロードに失敗しました。')
  } finally {
    sending.value = false
  }
}

function onAvatarCropCancel() {
  showAvatarCrop.value = false
  avatarFile.value = null
}

function onLciqImageChange(e) {
  const file = e.target.files?.[0]
  e.target.value = ''
  if (!file) return
  lciqFile.value = file
  showLciqCrop.value = true
}

async function onLciqCropConfirm(croppedFile) {
  showLciqCrop.value = false
  lciqFile.value = null
  sending.value = true
  err.value = ''
  try {
    const fd = new FormData()
    fd.append('image', croppedFile, 'lciq.jpg')
    const { data } = await api.post('me/lciq-image/', fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    userStore.setMe(data)
    me.value = data
  } catch (e) {
    err.value = extractApiError(e, 'LCIQ画像のアップロードに失敗しました。')
  } finally {
    sending.value = false
  }
}

function onLciqCropCancel() {
  showLciqCrop.value = false
  lciqFile.value = null
}

async function finish(destination = '/search') {
  if (sending.value) return
  await saveProgress()
  if (err.value) return
  router.push(destination)
}
</script>

<template>
  <div class="ob-page">
    <header class="ob-topbar">
      <button
        v-if="step > 1 && step < TOTAL_STEPS"
        type="button"
        class="ob-icon-btn"
        aria-label="前のステップへ戻る"
        :disabled="sending"
        @click="back"
      >
        <IconArrowLeft :size="22" :stroke-width="1.75" aria-hidden="true" />
      </button>
      <span v-else class="ob-topbar__spacer" aria-hidden="true" />

      <div class="ob-topbar__center">
        <span class="ob-topbar__step tabular-nums">ステップ {{ step }} / {{ TOTAL_STEPS }}</span>
        <div
          class="ob-step-bars"
          role="progressbar"
          :aria-valuenow="step"
          :aria-valuemin="1"
          :aria-valuemax="TOTAL_STEPS"
          :aria-label="`初期設定 ステップ ${step} / ${TOTAL_STEPS}`"
        >
          <span
            v-for="n in TOTAL_STEPS"
            :key="n"
            class="ob-step-bar"
            :class="{
              'is-done': n < step,
              'is-current': n === step,
            }"
          />
        </div>
      </div>

      <span class="ob-topbar__spacer" aria-hidden="true" />
    </header>

    <StateFeedback
      v-if="loadError"
      state="error"
      title="初期設定を読み込めませんでした"
      :message="loadError"
      action-label="もう一度読み込む"
      @retry="reloadMe"
    />

    <StateFeedback
      v-else-if="initialLoading"
      state="loading"
      title="準備しています…"
    />

    <div v-else class="ob-body">
      <p v-if="err" role="alert" class="ob-error">{{ err }}</p>

      <!-- Step 1: ニックネーム + お相手の対象 -->
      <template v-if="step === 1">
        <div class="ob-intro">
          <h1 class="ob-heading">
            はじめまして<template v-if="me?.username">、{{ me.username }}さん</template>
          </h1>
          <p class="ob-lead">まずは表示名と、お探しの対象だけ教えてください。</p>
        </div>

        <section class="ob-card">
          <div class="ob-field">
            <label for="ob-nickname" class="ob-label">
              <span>ニックネーム</span>
              <span class="ob-req-pill">必須</span>
            </label>
            <p class="ob-hint">本名でなくて大丈夫です。あとからいつでも変更できます。</p>
            <input
              id="ob-nickname"
              v-model.trim="form.nickname"
              type="text"
              class="ob-input"
              maxlength="50"
              placeholder="例：たろう"
            />
          </div>

          <div class="ob-field">
            <span class="ob-label">
              <span>お相手の対象</span>
              <span class="ob-req-pill">必須</span>
            </span>
            <p class="ob-hint">出会いを希望する性別を選んでください。</p>
            <div class="ob-split" role="radiogroup" aria-label="お相手の対象">
              <label
                v-for="p in SEXUAL_PREF_OPTIONS"
                :key="p.value"
                :for="`sexual-object-pref-${p.value}`"
                class="ob-option"
                :class="{ 'is-selected': form.sexual_object_pref === p.value }"
              >
                <input
                  :id="`sexual-object-pref-${p.value}`"
                  v-model="form.sexual_object_pref"
                  type="radio"
                  name="sexual_object_pref"
                  :value="p.value"
                  class="visually-hidden"
                />
                <IconCheck
                  v-if="form.sexual_object_pref === p.value"
                  :size="16"
                  :stroke-width="2.25"
                  aria-hidden="true"
                />
                <span>{{ p.label }}</span>
              </label>
            </div>
          </div>
        </section>
      </template>

      <!-- Step 2: プロフィール写真 -->
      <template v-else-if="step === 2">
        <div class="ob-intro">
          <h1 class="ob-heading">プロフィール写真</h1>
          <p class="ob-lead">あなたの雰囲気が伝わる1枚を選んでみましょう。あとから変更・追加もできます。</p>
        </div>

        <section class="ob-card">
          <label class="ob-uploader" :class="{ 'has-image': Boolean(me?.profile_image_url) }">
            <img
              v-if="me?.profile_image_url"
              :src="me.profile_image_url"
              alt="設定中のプロフィール写真"
              class="ob-uploader__img"
            />
            <div v-else class="ob-uploader__placeholder">
              <IconCameraPlus :size="32" :stroke-width="1.5" aria-hidden="true" />
              <span>タップして写真を選ぶ</span>
            </div>
            <span v-if="me?.profile_image_url" class="ob-uploader__pill">
              <IconCameraPlus :size="16" :stroke-width="1.75" aria-hidden="true" />
              <span>写真を変更</span>
            </span>
            <input
              type="file"
              accept="image/*"
              class="visually-hidden"
              :disabled="sending"
              @change="onAvatarChange"
            />
          </label>
        </section>
      </template>

      <!-- Step 3: 基本情報 -->
      <template v-else-if="step === 3">
        <div class="ob-intro">
          <h1 class="ob-heading">基本情報</h1>
          <p class="ob-lead">分かる範囲で大丈夫です。入力するほどおすすめ精度と信頼度が上がります。</p>
        </div>

        <section class="ob-card">
          <div class="ob-field">
            <span class="ob-label">ご自身の性別</span>
            <div class="ob-split" role="radiogroup" aria-label="ご自身の性別">
              <label
                v-for="g in GENDER_OPTIONS"
                :key="g.value"
                :for="`gender-${g.value}`"
                class="ob-option"
                :class="{ 'is-selected': form.gender === g.value }"
              >
                <input
                  :id="`gender-${g.value}`"
                  v-model="form.gender"
                  type="radio"
                  name="gender"
                  :value="g.value"
                  class="visually-hidden"
                />
                <IconCheck
                  v-if="form.gender === g.value"
                  :size="16"
                  :stroke-width="2.25"
                  aria-hidden="true"
                />
                <span>{{ g.label }}</span>
              </label>
            </div>
          </div>

          <div class="ob-field">
            <span class="ob-label">血液型</span>
            <div class="ob-split ob-split--quad" role="radiogroup" aria-label="血液型">
              <label
                v-for="b in BLOODS"
                :key="b"
                :for="`blood-${b}`"
                class="ob-option"
                :class="{ 'is-selected': form.blood_type === b }"
              >
                <input
                  :id="`blood-${b}`"
                  v-model="form.blood_type"
                  type="radio"
                  name="blood_type"
                  :value="b"
                  class="visually-hidden"
                />
                <span>{{ b }}型</span>
              </label>
            </div>
          </div>

          <div class="ob-field">
            <span class="ob-label">生年月日</span>
            <p class="ob-hint">年齢表示に使用します（半角数字）。</p>
            <div class="ob-dob-grid">
              <label class="ob-dob-cell">
                <span class="ob-dob-cell__label">年</span>
                <input
                  v-model="dob.y"
                  type="number"
                  inputmode="numeric"
                  class="ob-input ob-input--center tabular-nums"
                  placeholder="1995"
                  min="1900"
                  max="2100"
                  aria-label="生年"
                />
              </label>
              <label class="ob-dob-cell">
                <span class="ob-dob-cell__label">月</span>
                <input
                  v-model="dob.m"
                  type="number"
                  inputmode="numeric"
                  class="ob-input ob-input--center tabular-nums"
                  placeholder="1"
                  min="1"
                  max="12"
                  aria-label="生月"
                />
              </label>
              <label class="ob-dob-cell">
                <span class="ob-dob-cell__label">日</span>
                <input
                  v-model="dob.d"
                  type="number"
                  inputmode="numeric"
                  class="ob-input ob-input--center tabular-nums"
                  placeholder="1"
                  min="1"
                  max="31"
                  aria-label="生日"
                />
              </label>
            </div>
          </div>

          <div class="ob-field">
            <label for="ob-area" class="ob-label">主な活動エリア</label>
            <p class="ob-hint">よく過ごす街や市区町村を入力してください。</p>
            <input
              id="ob-area"
              v-model.trim="form.main_area"
              type="text"
              class="ob-input"
              placeholder="例：渋谷 / 新宿など"
            />
          </div>
        </section>
      </template>

      <!-- Step 4: LCIQスコア -->
      <template v-else-if="step === 4">
        <div class="ob-intro">
          <h1 class="ob-heading">LCIQスコア</h1>
          <p class="ob-lead">
            6つの恋愛力を可視化する LCIQ 診断の結果を登録できます。
            <router-link to="/h2lciq" class="ob-inline-link">LCIQとは？</router-link>
          </p>
        </div>

        <section class="ob-card">
          <div class="ob-field">
            <label for="ob-lciq-score" class="ob-label">LCIQスコア</label>
            <input
              id="ob-lciq-score"
              v-model="form.lciq_score"
              type="number"
              inputmode="numeric"
              class="ob-input tabular-nums"
              min="0"
              max="999"
              placeholder="例：120"
            />
          </div>

          <div class="ob-field">
            <span class="ob-label">診断スクリーンショット</span>
            <p class="ob-hint">診断画面のスクリーンショットがあれば登録できます（任意）。</p>
            <label class="ob-uploader ob-uploader--square" :class="{ 'has-image': Boolean(me?.lciq_image_url) }">
              <img
                v-if="me?.lciq_image_url"
                :src="me.lciq_image_url"
                alt="登録済みのLCIQ画像"
                class="ob-uploader__img"
              />
              <div v-else class="ob-uploader__placeholder">
                <IconSparkles :size="28" :stroke-width="1.5" aria-hidden="true" />
                <span>タップして画像を選ぶ</span>
              </div>
              <span v-if="me?.lciq_image_url" class="ob-uploader__pill">
                <IconCameraPlus :size="16" :stroke-width="1.75" aria-hidden="true" />
                <span>画像を変更</span>
              </span>
              <input
                type="file"
                accept="image/*"
                class="visually-hidden"
                :disabled="sending"
                @change="onLciqImageChange"
              />
            </label>
          </div>
        </section>
      </template>

      <!-- Step 5: 完了 -->
      <template v-else>
        <section class="ob-card ob-done">
          <span class="ob-done__icon" aria-hidden="true">
            <IconCircleCheck :size="36" :stroke-width="1.75" />
          </span>
          <h1 class="ob-done__title">準備が整いました</h1>
          <p class="ob-done__desc">
            プロフィール設定ありがとうございます。<br />
            まずは気になるお相手を探してみましょう。本人確認を進めると鮮明な写真とトークも解放されます。
          </p>
        </section>
      </template>

      <!-- フロー末尾アクション -->
      <div class="ob-actions">
        <template v-if="step < TOTAL_STEPS">
          <button
            type="button"
            class="ob-btn-primary"
            :disabled="!canNext"
            :aria-busy="sending"
            @click="next"
          >
            {{ sending ? '保存中…' : '次へ進む' }}
          </button>

          <button
            v-if="step >= 2 && step <= 4"
            type="button"
            class="ob-btn-secondary"
            :disabled="sending"
            @click="next"
          >
            あとで入力する
          </button>
        </template>

        <template v-else>
          <button
            type="button"
            class="ob-btn-primary"
            :disabled="sending"
            :aria-busy="sending"
            @click="finish('/search')"
          >
            {{ sending ? '保存中…' : 'お相手を探しに行く' }}
          </button>

          <button
            type="button"
            class="ob-btn-secondary"
            :disabled="sending"
            @click="finish('/mypage')"
          >
            マイページを見る
          </button>
        </template>
      </div>
    </div>

    <!-- プロフィール写真トリミング（共通シート） -->
    <ImageCropModal
      :show="showAvatarCrop"
      :file="avatarFile"
      title="プロフィール写真を調整"
      :aspect-ratio="1"
      confirm-label="この写真を使う"
      @confirm="onAvatarCropConfirm"
      @cancel="onAvatarCropCancel"
    />

    <!-- LCIQスクショトリミング（自由比率） -->
    <ImageCropModal
      :show="showLciqCrop"
      :file="lciqFile"
      title="LCIQ画像を調整"
      :aspect-ratio="null"
      confirm-label="この画像を使う"
      @confirm="onLciqCropConfirm"
      @cancel="onLciqCropCancel"
    />
  </div>
</template>
