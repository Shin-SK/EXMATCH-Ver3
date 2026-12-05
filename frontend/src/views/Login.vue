<!-- src/views/Login.vue -->
<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  IconAlertCircle,
  IconEye,
  IconEyeOff,
  IconInfoCircle,
  IconLoader2,
} from '@tabler/icons-vue'
import { extractApiError } from '@/api'
import { useAuth } from '@/stores/useAuth'

const route = useRoute()
const router = useRouter()
const auth = useAuth()

const form = ref({
  username: typeof route.query.username === 'string' ? route.query.username : '',
  password: '',
})
const showPw = ref(false)
const sending = ref(false)
const err = ref('')
const touched = ref({ username: false, password: false })

const usernameError = computed(() =>
  touched.value.username && !form.value.username ? 'ユーザー名を入力してください。' : '',
)
const passwordError = computed(() =>
  touched.value.password && !form.value.password ? 'パスワードを入力してください。' : '',
)

const canSubmit = computed(() =>
  Boolean(form.value.username && form.value.password) && !sending.value,
)

async function submit() {
  touched.value.username = true
  touched.value.password = true
  if (!canSubmit.value || sending.value) return
  err.value = ''
  sending.value = true
  try {
    await auth.login(form.value.username, form.value.password)
    const n = route.query.next
    const candidate = Array.isArray(n) ? n[0] : n
    const next = typeof candidate === 'string' && /^\/(?![\/\\])/.test(candidate)
      ? candidate
      : '/search'
    await router.push(next)
  } catch (e) {
    err.value = extractApiError(e, 'ログインに失敗しました。ユーザー名とパスワードをご確認ください。')
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <div class="app-backdrop">
    <div class="app-shell guest-shell">
      <main class="main-scroll auth-scroll">
        <div class="auth-page">
          <header class="auth-brand">
            <router-link :to="{ name: 'home' }" class="auth-brand__logo">EXMATCH</router-link>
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
                <label for="login-username" class="auth-label">ユーザー名</label>
                <input
                  id="login-username"
                  v-model.trim="form.username"
                  type="text"
                  class="auth-input"
                  :class="{ 'is-invalid': Boolean(usernameError) }"
                  :aria-invalid="Boolean(usernameError)"
                  autocomplete="username"
                  placeholder="ユーザー名を入力"
                  autofocus
                  @blur="touched.username = true"
                  @keydown.enter.prevent="submit"
                />
                <p v-if="usernameError" class="auth-field-error" role="alert">{{ usernameError }}</p>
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
