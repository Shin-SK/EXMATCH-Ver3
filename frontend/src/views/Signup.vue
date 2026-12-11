<!-- src/views/Signup.vue -->
<script setup>
import { computed, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  IconAlertCircle,
  IconArrowLeft,
  IconEye,
  IconEyeOff,
  IconLoader2,
  IconSparkles,
} from '@tabler/icons-vue'
import { extractApiError, lightRegister } from '@/api'
import { privacyUrl, termsUrl } from '@/legalLinks'
import { useAuth } from '@/stores/useAuth'
import { useUser } from '@/stores/useUser'

const route = useRoute()
const router = useRouter()
const auth = useAuth()
const userStore = useUser()

const GENDER_OPTIONS = [
  { value: 'male', label: '男性' },
  { value: 'female', label: '女性' },
]

const form = reactive({
  nickname: '',
  gender: '',
  sexual_object_pref: '',
  email: typeof route.query.email === 'string' ? route.query.email : '',
  password: '',
})

const agreed = ref(false)
const prefManuallyChosen = ref(false)
const showPassword = ref(false)
const sending = ref(false)
const err = ref('')
const fieldErr = ref({})

function selectGender(val) {
  form.gender = val
  clearFieldError('gender')
  if (!prefManuallyChosen.value) {
    form.sexual_object_pref = val === 'male' ? 'female' : 'male'
    clearFieldError('sexual_object_pref')
  }
}

function selectPref(val) {
  prefManuallyChosen.value = true
  form.sexual_object_pref = val
  clearFieldError('sexual_object_pref')
}

function clearFieldError(key) {
  if (fieldErr.value[key]) {
    const next = { ...fieldErr.value }
    delete next[key]
    fieldErr.value = next
  }
}

function fieldMessages(key) {
  const raw = fieldErr.value?.[key]
  if (!raw) return []
  return Array.isArray(raw) ? raw : [String(raw)]
}

const canSubmit = computed(() =>
  Boolean(
    form.nickname.trim()
    && form.gender
    && form.sexual_object_pref
    && form.email.trim()
    && form.password
    && agreed.value,
  ) && !sending.value,
)

async function submit() {
  if (!canSubmit.value || sending.value) return
  sending.value = true
  err.value = ''
  fieldErr.value = {}
  try {
    const res = await lightRegister({
      nickname: form.nickname.trim(),
      gender: form.gender,
      sexual_object_pref: form.sexual_object_pref,
      email: form.email.trim(),
      password: form.password,
    })
    auth.setToken(res.key)
    if (res.me) {
      userStore.me = res.me
    }
    await router.replace('/search')
  } catch (e) {
    const data = e?.response?.data
    fieldErr.value = (data && typeof data === 'object' && !Array.isArray(data)) ? data : {}
    err.value = extractApiError(e, '登録に失敗しました。入力内容をご確認ください。')
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <div class="app-backdrop">
    <div class="app-shell guest-shell">
      <main class="main-scroll auth-scroll">
        <div class="auth-topbar">
          <router-link :to="{ name: 'home' }" class="auth-topbar__back">
            <IconArrowLeft :size="18" :stroke-width="2" aria-hidden="true" />
            <span>トップへ戻る</span>
          </router-link>
        </div>
        <div class="auth-page auth-page--signup">
    <header class="auth-brand">
      <router-link :to="{ name: 'home' }" class="auth-brand__logo" aria-label="EXMATCH ホーム">
        <img src="/img/logo.svg" alt="EXMATCH" class="auth-brand__logo-img" />
      </router-link>
      <p class="auth-brand__sub">30秒のかんたん登録ですぐにお相手を見られます</p>
    </header>

    <section class="auth-card signup-card" aria-labelledby="signup-heading">
      <div class="signup-head">
        <span class="signup-badge">
          <IconSparkles :size="14" :stroke-width="2" aria-hidden="true" />
          <span>無料・約30秒</span>
        </span>
        <h1 id="signup-heading" class="auth-card__title">かんたん新規登録</h1>
        <p class="auth-card__lead">
          まずは5つの入力だけでスタート。プロフィール詳細や本人確認は、気になったお相手を見つけたあとから進められます。
        </p>
      </div>

      <div v-if="err" class="auth-banner auth-banner--danger" role="alert">
        <IconAlertCircle :size="18" :stroke-width="1.75" class="auth-banner__icon" aria-hidden="true" />
        <span>{{ err }}</span>
      </div>

      <form class="auth-form" novalidate @submit.prevent="submit">
        <!-- 1. ニックネーム -->
        <div class="auth-field">
          <label for="signup-nickname" class="auth-label">ニックネーム</label>
          <input
            id="signup-nickname"
            v-model.trim="form.nickname"
            type="text"
            maxlength="30"
            required
            class="auth-input"
            :class="{ 'is-invalid': fieldMessages('nickname').length > 0 }"
            :aria-invalid="fieldMessages('nickname').length > 0"
            autocomplete="nickname"
            placeholder="例：ゆうき（アプリ内で表示されます）"
            @input="clearFieldError('nickname')"
          />
          <div v-if="fieldMessages('nickname').length" class="auth-field-error" role="alert">
            <div v-for="(m, i) in fieldMessages('nickname')" :key="i">{{ m }}</div>
          </div>
        </div>

        <!-- 2. あなたの性別 -->
        <fieldset class="signup-fieldset">
          <legend class="auth-label">あなたの性別</legend>
          <div class="signup-segment" role="group" aria-label="あなたの性別">
            <button
              v-for="opt in GENDER_OPTIONS"
              :key="opt.value"
              type="button"
              class="signup-segment__btn"
              :class="{ 'is-active': form.gender === opt.value }"
              :aria-pressed="form.gender === opt.value"
              @click="selectGender(opt.value)"
            >
              {{ opt.label }}
            </button>
          </div>
          <div v-if="fieldMessages('gender').length" class="auth-field-error" role="alert">
            <div v-for="(m, i) in fieldMessages('gender')" :key="i">{{ m }}</div>
          </div>
        </fieldset>

        <!-- 3. 探しているお相手の性別 -->
        <fieldset class="signup-fieldset">
          <legend class="auth-label">探しているお相手の性別</legend>
          <div class="signup-segment" role="group" aria-label="探しているお相手の性別">
            <button
              v-for="opt in GENDER_OPTIONS"
              :key="opt.value"
              type="button"
              class="signup-segment__btn"
              :class="{ 'is-active': form.sexual_object_pref === opt.value }"
              :aria-pressed="form.sexual_object_pref === opt.value"
              @click="selectPref(opt.value)"
            >
              {{ opt.label }}
            </button>
          </div>
          <div v-if="fieldMessages('sexual_object_pref').length" class="auth-field-error" role="alert">
            <div v-for="(m, i) in fieldMessages('sexual_object_pref')" :key="i">{{ m }}</div>
          </div>
        </fieldset>

        <!-- 4. メールアドレス -->
        <div class="auth-field">
          <label for="signup-email" class="auth-label">メールアドレス</label>
          <input
            id="signup-email"
            v-model.trim="form.email"
            type="email"
            inputmode="email"
            required
            class="auth-input"
            :class="{ 'is-invalid': fieldMessages('email').length > 0 }"
            :aria-invalid="fieldMessages('email').length > 0"
            autocomplete="email"
            placeholder="user@example.com"
            @input="clearFieldError('email')"
          />
          <div v-if="fieldMessages('email').length" class="auth-field-error" role="alert">
            <div v-for="(m, i) in fieldMessages('email')" :key="i">{{ m }}</div>
          </div>
        </div>

        <!-- 5. パスワード -->
        <div class="auth-field">
          <label for="signup-password" class="auth-label">パスワード</label>
          <div class="auth-pw-wrap">
            <input
              id="signup-password"
              v-model="form.password"
              :type="showPassword ? 'text' : 'password'"
              required
              class="auth-input auth-input--pw"
              :class="{ 'is-invalid': fieldMessages('password').length > 0 }"
              :aria-invalid="fieldMessages('password').length > 0"
              autocomplete="new-password"
              placeholder="8文字以上で設定してください"
              @input="clearFieldError('password')"
            />
            <button
              type="button"
              class="auth-pw-toggle"
              :aria-label="showPassword ? 'パスワードを隠す' : 'パスワードを表示'"
              @click="showPassword = !showPassword"
            >
              <IconEyeOff v-if="showPassword" :size="20" :stroke-width="1.75" aria-hidden="true" />
              <IconEye v-else :size="20" :stroke-width="1.75" aria-hidden="true" />
            </button>
          </div>
          <div v-if="fieldMessages('password').length" class="auth-field-error" role="alert">
            <div v-for="(m, i) in fieldMessages('password')" :key="i">{{ m }}</div>
          </div>
        </div>

        <!-- 規約同意 -->
        <label class="signup-consent" for="signup-agree">
          <input
            id="signup-agree"
            v-model="agreed"
            type="checkbox"
            class="signup-consent__box"
            required
          />
          <span class="signup-consent__text">
            <a v-if="termsUrl" :href="termsUrl" target="_blank" rel="noopener noreferrer" @click.stop>利用規約</a>
            <span v-else class="signup-consent__term">利用規約</span>
            および
            <a v-if="privacyUrl" :href="privacyUrl" target="_blank" rel="noopener noreferrer" @click.stop>プライバシーポリシー</a>
            <span v-else class="signup-consent__term">プライバシーポリシー</span>
            に同意します
          </span>
        </label>

        <button class="auth-submit" type="submit" :disabled="!canSubmit" :aria-busy="sending">
          <IconLoader2 v-if="sending" :size="18" :stroke-width="2" class="auth-spin" aria-hidden="true" />
          <span>{{ sending ? '登録しています…' : '登録してすぐお相手を見る' }}</span>
        </button>
      </form>
    </section>

    <div class="auth-footer-cta">
      <p class="auth-footer-cta__text">すでにアカウントをお持ちの方</p>
      <router-link class="auth-secondary-btn" :to="{ name: 'login' }">
        ログインへ
      </router-link>
    </div>
        </div>
      </main>
    </div>
  </div>
</template>
