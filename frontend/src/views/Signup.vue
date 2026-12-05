<!-- src/views/Signup.vue -->
<script setup>
import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'
import {
  IconAlertCircle,
  IconEye,
  IconEyeOff,
  IconLoader2,
  IconMailCheck,
} from '@tabler/icons-vue'
import { register } from '@/api'
import { privacyUrl, termsUrl } from '@/legalLinks'

const route = useRoute()

const form = ref({
  username: '',
  email: typeof route.query.email === 'string' ? route.query.email : '',
  password1: '',
})
const showPassword = ref(false)
const sending = ref(false)
const ok = ref(false)
const err = ref('')
const fieldErr = ref({})

const canSubmit = computed(() =>
  Boolean(form.value.username && form.value.email && form.value.password1) && !sending.value,
)

async function submit() {
  if (!canSubmit.value) return
  sending.value = true
  ok.value = false
  err.value = ''
  fieldErr.value = {}
  try {
    await register({ ...form.value, password2: form.value.password1 })
    ok.value = true
  } catch (e) {
    // dj-rest-auth は {field: ["error", ...]} 形式を返す
    const data = e?.response?.data || {}
    fieldErr.value = data
    err.value = data?.detail
      || data?.non_field_errors?.[0]
      || '登録に失敗しました。入力内容をご確認ください。'
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <div class="auth-page auth-page--embedded">
    <header class="auth-brand">
      <router-link :to="{ name: 'home' }" class="auth-brand__logo">EXMATCH</router-link>
      <p class="auth-brand__sub">まずは簡単な登録から始められます</p>
    </header>

    <!-- 登録完了画面 -->
    <section v-if="ok" class="auth-card signup-success" aria-labelledby="signup-done-heading">
      <div class="signup-success__icon" aria-hidden="true">
        <IconMailCheck :size="28" :stroke-width="1.75" />
      </div>
      <h1 id="signup-done-heading" class="auth-card__title">確認メールを送信しました</h1>
      <p role="status" class="signup-success__message">
        登録メールを送信しました。メールの案内に従って確認を完了してください。
      </p>
      <router-link
        :to="{ name: 'login', query: { username: form.username, next: '/search' } }"
        class="auth-submit"
      >
        確認後にログイン
      </router-link>
    </section>

    <!-- 新規登録フォーム -->
    <section v-else class="auth-card" aria-labelledby="signup-heading">
      <h1 id="signup-heading" class="auth-card__title">新規登録</h1>
      <p class="auth-card__lead">
        メールを確認すると、お相手を探せます。プロフィールや証明書はあとから登録できます。
      </p>

      <div v-if="err" class="auth-banner auth-banner--danger" role="alert">
        <IconAlertCircle :size="18" :stroke-width="1.75" class="auth-banner__icon" aria-hidden="true" />
        <span>{{ err }}</span>
      </div>

      <form class="auth-form" @submit.prevent="submit">
        <div class="auth-field">
          <label for="signup-username" class="auth-label">ユーザー名</label>
          <input
            id="signup-username"
            v-model.trim="form.username"
            type="text"
            required
            class="auth-input"
            :class="{ 'is-invalid': Boolean(fieldErr.username) }"
            :aria-invalid="Boolean(fieldErr.username)"
            autocomplete="username"
            placeholder="半角英数字など"
          />
          <div v-if="fieldErr.username" class="auth-field-error" role="alert">
            <div v-for="(m, i) in fieldErr.username" :key="i">{{ m }}</div>
          </div>
        </div>

        <div class="auth-field">
          <label for="signup-email" class="auth-label">メールアドレス</label>
          <input
            id="signup-email"
            v-model.trim="form.email"
            type="email"
            inputmode="email"
            required
            class="auth-input"
            :class="{ 'is-invalid': Boolean(fieldErr.email) }"
            :aria-invalid="Boolean(fieldErr.email)"
            autocomplete="email"
            placeholder="user@example.com"
          />
          <div v-if="fieldErr.email" class="auth-field-error" role="alert">
            <div v-for="(m, i) in fieldErr.email" :key="i">{{ m }}</div>
          </div>
        </div>

        <div class="auth-field">
          <label for="signup-password" class="auth-label">パスワード</label>
          <div class="auth-pw-wrap">
            <input
              id="signup-password"
              v-model="form.password1"
              :type="showPassword ? 'text' : 'password'"
              required
              class="auth-input auth-input--pw"
              :class="{ 'is-invalid': Boolean(fieldErr.password1) }"
              :aria-invalid="Boolean(fieldErr.password1)"
              autocomplete="new-password"
              placeholder="8文字以上で設定してください"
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
          <div v-if="fieldErr.password1" class="auth-field-error" role="alert">
            <div v-for="(m, i) in fieldErr.password1" :key="i">{{ m }}</div>
          </div>
        </div>

        <button class="auth-submit" type="submit" :disabled="!canSubmit">
          <IconLoader2 v-if="sending" :size="18" :stroke-width="2" class="auth-spin" aria-hidden="true" />
          <span>{{ sending ? '登録中…' : '登録する' }}</span>
        </button>
      </form>

      <p v-if="termsUrl && privacyUrl" class="signup-legal">
        登録前に
        <a :href="termsUrl" target="_blank" rel="noopener noreferrer">利用規約</a>
        と
        <a :href="privacyUrl" target="_blank" rel="noopener noreferrer">プライバシーポリシー</a>
        をご確認ください。
      </p>
    </section>

    <div v-if="!ok" class="auth-footer-cta">
      <p class="auth-footer-cta__text">すでにアカウントをお持ちの方</p>
      <router-link class="auth-secondary-btn" :to="{ name: 'login' }">
        ログインへ
      </router-link>
    </div>
  </div>
</template>
