<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '@/api'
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
const pending = ref(false)
const done = ref(false)
const error = ref('')

async function submit() {
  if (pending.value || done.value) return
  error.value = ''
  if (confirming && password.value !== confirmation.value) {
    error.value = '入力したパスワードが一致しません。'
    return
  }
  pending.value = true
  try {
    if (confirming) {
      await api.post('auth/password/reset/confirm/', {
        uid, token, new_password1: password.value, new_password2: confirmation.value,
      })
      auth.setToken('')
      await router.replace({ name: 'password-reset' })
    } else {
      await api.post('auth/password/reset/', { email: email.value.trim() })
    }
    done.value = true
  } catch (failure) {
    const details = failure.response?.data
    error.value = details?.new_password2?.[0] || details?.new_password1?.[0] ||
      (confirming ? '再設定できませんでした。リンクの期限と入力を確認してください。' : '送信できませんでした。時間をおいてお試しください。')
  } finally {
    pending.value = false
  }
}
</script>

<template>
  <main class="container py-5" style="max-width: 520px">
    <h1 class="h3 mb-4">パスワード再設定</h1>
    <p v-if="error" role="alert" class="alert alert-danger">{{ error }}</p>
    <template v-if="done">
      <p role="status">{{ confirming ? 'パスワードを更新しました。' : '登録されている場合は、再設定の案内をメールでお送りします。' }}</p>
      <router-link :to="{ name: 'login' }" class="btn btn-primary">ログインへ</router-link>
    </template>
    <form v-else @submit.prevent="submit">
      <template v-if="confirming">
        <label for="reset-password" class="form-label">新しいパスワード</label>
        <input id="reset-password" v-model="password" type="password" autocomplete="new-password" required class="form-control mb-3">
        <label for="reset-confirmation" class="form-label">新しいパスワード（確認）</label>
        <input id="reset-confirmation" v-model="confirmation" type="password" autocomplete="new-password" required class="form-control mb-3">
      </template>
      <template v-else>
        <label for="reset-email" class="form-label">登録したメールアドレス</label>
        <input id="reset-email" v-model="email" type="email" autocomplete="email" required class="form-control mb-3">
      </template>
      <button type="submit" class="btn btn-primary" :disabled="pending">{{ confirming ? 'パスワードを更新' : '再設定メールを送る' }}</button>
      <router-link :to="{ name: 'login' }" class="btn btn-link">ログインへ戻る</router-link>
    </form>
  </main>
</template>
