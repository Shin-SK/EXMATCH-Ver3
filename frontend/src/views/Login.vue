<!-- src/views/Login.vue -->
<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  IconAlertCircle,
  IconArrowLeft,
  IconEye,
  IconEyeOff,
  IconInfoCircle,
  IconLoader2,
} from '@tabler/icons-vue'
import { api, extractApiError } from '@/api'
import { useAuth } from '@/stores/useAuth'

const route = useRoute()
const router = useRouter()
const auth = useAuth()

const initialIdentifier =
  typeof route.query.email === 'string'
    ? route.query.email
    : typeof route.query.username === 'string'
      ? route.query.username
      : ''

const form = ref({
  identifier: initialIdentifier,
  password: '',
})
const showPw = ref(false)
const sending = ref(false)
const err = ref('')
const touched = ref({ identifier: false, password: false })

const identifierError = computed(() =>
  touched.value.identifier && !form.value.identifier
    ? 'メールアドレスまたはユーザー名を入力してください。'
    : '',
)
const passwordError = computed(() =>
  touched.value.password && !form.value.password ? 'パスワードを入力してください。' : '',
)

const canSubmit = computed(() =>
  Boolean(form.value.identifier && form.value.password) && !sending.value,
)

async function submit() {
  touched.value.identifier = true
  touched.value.password = true
  if (!canSubmit.value || sending.value) return
  err.value = ''
  sending.value = true
  try {
    const id = form.value.identifier.trim()
    const payload = id.includes('@')
      ? { email: id, password: form.value.password }
      : { username: id, password: form.value.password }
    const { data } = await api.post('auth/login/', payload)
    auth.setToken(data.key)
    const n = route.query.next
    const candidate = Array.isArray(n) ? n[0] : n
    const next = typeof candidate === 'string' && /^\/(?![\/\\])/.test(candidate)
      ? candidate
      : '/search'
    await router.push(next)
  } catch (e) {
    err.value = extractApiError(
      e,
      'ログインに失敗しました。メールアドレス（またはユーザー名）とパスワードをご確認ください。',
    )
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
        <div class="auth-page">
          <header class="auth-brand">
            <router-link :to="{ name: 'home' }" class="auth-brand__logo" aria-label="EXMATCH ホーム">
              <img src="/img/logo.svg" alt="EXMATCH" class="auth-brand__logo-img" />
            </router-link>
            <p class="auth-brand__sub">誠実な出会いのための婚活マッチング</p>
          </header>

          <section class="auth-card" aria-labelledby="login-heading">
            <h1 id="login-heading" class="auth-card__title">ログイン</h1>

            <div
              v-if="route.query.verified === '0'"
              class="auth-banner auth-banner--warning"
              role="status"
            >
              <IconInfoCircle :size="18" :stroke-width="1.75" class="auth-banner__icon" aria-hidden="true" />
              <span>確認リンクをご利用いただけません。メールのリンクをご確認ください。</span>
            </div>

            <div v-if="err" class="auth-banner auth-banner--danger" role="alert">
              <IconAlertCircle :size="18" :stroke-width="1.75" class="auth-banner__icon" aria-hidden="true" />
              <span>{{ err }}</span>
            </div>

            <form class="auth-form" novalidate @submit.prevent="submit">
              <div class="auth-field">
                <label for="login-identifier" class="auth-label">メールアドレス（またはユーザー名）</label>
                <input
                  id="login-identifier"
                  v-model.trim="form.identifier"
                  type="text"
                  inputmode="email"
                  class="auth-input"
                  :class="{ 'is-invalid': Boolean(identifierError) }"
                  :aria-invalid="Boolean(identifierError)"
                  autocomplete="username"
                  placeholder="user@example.com"
                  autofocus
                  @blur="touched.identifier = true"
                  @keydown.enter.prevent="submit"
                />
                <p v-if="identifierError" class="auth-field-error" role="alert">{{ identifierError }}</p>
              </div>

              <div class="auth-field">
                <label for="login-password" class="auth-label">パスワード</label>
                <div class="auth-pw-wrap">
                  <input
                    id="login-password"
                    v-model="form.password"
                    :type="showPw ? 'text' : 'password'"
                    class="auth-input auth-input--pw"
                    :class="{ 'is-invalid': Boolean(passwordError) }"
                    :aria-invalid="Boolean(passwordError)"
                    autocomplete="current-password"
                    placeholder="パスワードを入力"
                    @blur="touched.password = true"
                    @keydown.enter.prevent="submit"
                  />
                  <button
                    type="button"
                    class="auth-pw-toggle"
                    :aria-label="showPw ? 'パスワードを隠す' : 'パスワードを表示'"
                    @click="showPw = !showPw"
                  >
                    <IconEyeOff v-if="showPw" :size="20" :stroke-width="1.75" aria-hidden="true" />
                    <IconEye v-else :size="20" :stroke-width="1.75" aria-hidden="true" />
                  </button>
                </div>
                <p v-if="passwordError" class="auth-field-error" role="alert">{{ passwordError }}</p>
              </div>

              <button class="auth-submit" type="submit" :disabled="!canSubmit" :aria-busy="sending">
                <IconLoader2 v-if="sending" :size="18" :stroke-width="2" class="auth-spin" aria-hidden="true" />
                <span>{{ sending ? 'ログイン中…' : 'ログイン' }}</span>
              </button>
            </form>

            <nav class="auth-links" aria-label="アカウント関連リンク">
              <router-link class="auth-link" :to="{ name: 'password-reset' }">
                パスワードをお忘れの方
              </router-link>
            </nav>
          </section>

          <div class="auth-footer-cta">
            <p class="auth-footer-cta__text">初めてご利用の方はこちら</p>
            <router-link class="auth-secondary-btn" :to="{ name: 'signup' }">
              新規会員登録
            </router-link>
          </div>
        </div>
      </main>
    </div>
  </div>
</template>
