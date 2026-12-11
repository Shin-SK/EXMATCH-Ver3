<!-- src/views/PasswordReset.vue -->
<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  IconAlertCircle,
  IconArrowLeft,
  IconCircleCheck,
  IconEye,
  IconEyeOff,
  IconKey,
  IconLoader2,
  IconMailCheck,
} from '@tabler/icons-vue'
import { api, extractApiError } from '@/api'
import { useAuth } from '@/stores/useAuth'

const route = useRoute()
const router = useRouter()
const auth = useAuth()

const params = new URLSearchParams(route.hash.slice(1))
const uid = params.get('uid')
const token = params.get('token')
const confirming = Boolean(uid && token)

const email = ref('')
const password = ref('')
const confirmation = ref('')
const showPw = ref(false)
const showConfirmPw = ref(false)
const pending = ref(false)
const done = ref(false)
const error = ref('')

const canSubmit = computed(() => {
  if (pending.value || done.value) return false
  if (confirming) return Boolean(password.value && confirmation.value)
  return Boolean(email.value.trim())
})

async function submit() {
  if (!canSubmit.value) return
  error.value = ''
  if (confirming && password.value !== confirmation.value) {
    error.value = '入力したパスワードが一致しません。'
    return
  }
  pending.value = true
  try {
    if (confirming) {
      await api.post('auth/password/reset/confirm/', {
        uid,
        token,
        new_password1: password.value,
        new_password2: confirmation.value,
      })
      auth.setToken('')
      await router.replace({ name: 'password-reset' })
    } else {
      await api.post('auth/password/reset/', { email: email.value.trim() })
    }
    done.value = true
  } catch (failure) {
    const details = failure?.response?.data
    error.value = details?.new_password2?.[0]
      || details?.new_password1?.[0]
      || extractApiError(
        failure,
        confirming
          ? '再設定できませんでした。リンクの期限と入力を確認してください。'
          : '送信できませんでした。時間をおいてお試しください。',
      )
  } finally {
    pending.value = false
  }
}
</script>

<template>
  <div class="app-backdrop">
    <div class="app-shell guest-shell">
      <main class="main-scroll auth-scroll">
        <div class="auth-topbar">
          <router-link :to="{ name: 'login' }" class="auth-topbar__back">
            <IconArrowLeft :size="18" :stroke-width="2" aria-hidden="true" />
            <span>ログインへ戻る</span>
          </router-link>
        </div>
        <div class="auth-page">
          <header class="auth-brand">
            <router-link :to="{ name: 'home' }" class="auth-brand__logo" aria-label="EXMATCH ホーム">
              <img src="/img/logo.svg" alt="EXMATCH" class="auth-brand__logo-img" />
            </router-link>
          </header>

          <section class="auth-card" aria-labelledby="reset-heading">
            <div class="auth-card__emblem" aria-hidden="true">
              <IconCircleCheck v-if="done && confirming" :size="26" :stroke-width="1.75" />
              <IconMailCheck v-else-if="done" :size="26" :stroke-width="1.75" />
              <IconKey v-else :size="26" :stroke-width="1.75" />
            </div>

            <h1 id="reset-heading" class="auth-card__title">パスワード再設定</h1>

            <div v-if="error" class="auth-banner auth-banner--danger" role="alert">
              <IconAlertCircle :size="18" :stroke-width="1.75" class="auth-banner__icon" aria-hidden="true" />
              <span>{{ error }}</span>
            </div>

            <template v-if="done">
              <p role="status" class="auth-card__lead auth-card__lead--center">
                {{
                  confirming
                    ? 'パスワードを更新しました。新しいパスワードでログインしてください。'
                    : '登録されている場合は、再設定の案内をメールでお送りします。'
                }}
              </p>
              <router-link :to="{ name: 'login' }" class="auth-submit">
                ログインへ
              </router-link>
            </template>

            <form v-else class="auth-form" @submit.prevent="submit">
              <p class="auth-card__lead">
                {{
                  confirming
                    ? '新しいパスワードを入力してください。'
                    : 'ご登録のメールアドレス宛に、再設定用のリンクをお送りします。'
                }}
              </p>

              <template v-if="confirming">
                <div class="auth-field">
                  <label for="reset-password" class="auth-label">新しいパスワード</label>
                  <div class="auth-pw-wrap">
                    <input
                      id="reset-password"
                      v-model="password"
                      :type="showPw ? 'text' : 'password'"
                      autocomplete="new-password"
                      required
                      class="auth-input auth-input--pw"
                      placeholder="新しいパスワードを入力"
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
                </div>

                <div class="auth-field">
                  <label for="reset-confirmation" class="auth-label">新しいパスワード（確認）</label>
                  <div class="auth-pw-wrap">
                    <input
                      id="reset-confirmation"
                      v-model="confirmation"
                      :type="showConfirmPw ? 'text' : 'password'"
                      autocomplete="new-password"
                      required
                      class="auth-input auth-input--pw"
                      placeholder="もう一度入力してください"
                    />
                    <button
                      type="button"
                      class="auth-pw-toggle"
                      :aria-label="showConfirmPw ? '確認用パスワードを隠す' : '確認用パスワードを表示'"
                      @click="showConfirmPw = !showConfirmPw"
                    >
                      <IconEyeOff v-if="showConfirmPw" :size="20" :stroke-width="1.75" aria-hidden="true" />
                      <IconEye v-else :size="20" :stroke-width="1.75" aria-hidden="true" />
                    </button>
                  </div>
                </div>
              </template>

              <template v-else>
                <div class="auth-field">
                  <label for="reset-email" class="auth-label">登録したメールアドレス</label>
                  <input
                    id="reset-email"
                    v-model.trim="email"
                    type="email"
                    inputmode="email"
                    autocomplete="email"
                    required
                    class="auth-input"
                    placeholder="user@example.com"
                  />
                </div>
              </template>

              <button type="submit" class="auth-submit" :disabled="!canSubmit" :aria-busy="pending">
                <IconLoader2 v-if="pending" :size="18" :stroke-width="2" class="auth-spin" aria-hidden="true" />
                <span>
                  {{
                    pending
                      ? '処理中…'
                      : confirming
                        ? 'パスワードを更新'
                        : '再設定メールを送る'
                  }}
                </span>
              </button>

              <nav class="auth-links" aria-label="戻るリンク">
                <router-link :to="{ name: 'login' }" class="auth-link">
                  ログインへ戻る
                </router-link>
              </nav>
            </form>
          </section>
        </div>
      </main>
    </div>
  </div>
</template>
