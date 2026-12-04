<script setup>
import { ref, computed } from 'vue'
import { useRoute } from 'vue-router'
import { register } from '@/api'
import { termsUrl, privacyUrl } from '@/legalLinks'
import { IconEye, IconEyeOff } from '@tabler/icons-vue'

const route  = useRoute()

const form = ref({
  username: '',
  email: route.query.email || '',
  password1: '',
})
const showPassword = ref(false)
const sending = ref(false)
const ok = ref(false)
const err = ref('')
const fieldErr = ref({})  // { username: ['...'], ... }

const canSubmit = computed(() =>
  form.value.username && form.value.email && form.value.password1 && !sending.value
)

async function submit(){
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
    err.value = data?.detail || '登録に失敗しました。入力内容をご確認ください。'
    // console.error(data)
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <div class="container py-4 min-vh-100 d-flex align-items-center justify-content-center" style="max-width:520px">
    <div class="w-100">
    <h1 class="h2 fw-bold my-3 text-center">新規登録</h1>

    <div v-if="ok" role="status" class="alert alert-success">
      登録メールを送信しました。メールの案内に従って確認を完了してください。
    </div>
    <div v-if="err" class="alert alert-danger">{{ err }}</div>

    <router-link v-if="ok" :to="{ name: 'login', query: { username: form.username, next: '/search' } }" class="btn btn-primary w-100">確認後にログイン</router-link>
    <form v-else @submit.prevent="submit">
      <p class="text-muted small">メールを確認すると、お相手を探せます。プロフィールや証明書はあとから登録できます。</p>
      <div class="mb-3">
        <label for="signup-username" class="form-label">ユーザー名</label>
        <input id="signup-username" required class="form-control" v-model.trim="form.username" autocomplete="username" />
        <div v-if="fieldErr.username" class="text-danger small mt-1">
          <div v-for="(m,i) in fieldErr.username" :key="i">{{ m }}</div>
        </div>
      </div>

      <div class="mb-3">
        <label for="signup-email" class="form-label">メールアドレス</label>
        <input id="signup-email" required class="form-control" type="email" v-model.trim="form.email" autocomplete="email" />
        <div v-if="fieldErr.email" class="text-danger small mt-1">
          <div v-for="(m,i) in fieldErr.email" :key="i">{{ m }}</div>
        </div>
      </div>

      <div class="mb-3">
        <label for="signup-password" class="form-label">パスワード</label>
        <div class="position-relative">
          <input id="signup-password" required :type="showPassword ? 'text' : 'password'" class="form-control pe-5" v-model="form.password1" autocomplete="new-password" />
          <button class="btn btn-outline-secondary position-absolute end-0 top-0 h-100 rounded-3 rounded-end pw-toggle" style="z-index: 9;" type="button" :aria-label="showPassword ? 'パスワードを隠す' : 'パスワードを表示'" @click="showPassword=!showPassword">
            <IconEyeOff v-if="showPassword" class="ms-1" />
            <IconEye v-else class="ms-1" />
          </button>
        </div>
        <div v-if="fieldErr.password1" class="text-danger small mt-1">
          <div v-for="(m,i) in fieldErr.password1" :key="i">{{ m }}</div>
        </div>
      </div>

      <button class="btn btn-primary w-100" type="submit" :disabled="!canSubmit">
        {{ sending ? '登録中…' : '登録する' }}
      </button>
    </form>

    <p v-if="!ok && termsUrl && privacyUrl" class="text-muted small mt-3">
      登録前に<a :href="termsUrl">利用規約</a>と<a :href="privacyUrl">プライバシーポリシー</a>をご確認ください。
    </p>
    </div>
  </div>
</template>

<style scoped>
.pw-toggle,
.pw-toggle:hover,
.pw-toggle:active,
.pw-toggle:focus,
.pw-toggle:focus-visible {
  box-shadow: none !important;
  outline: none !important;
}
</style>
