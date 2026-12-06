<!-- src/views/Contact.vue -->
<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  IconAlertCircle,
  IconCheck,
  IconChevronLeft,
  IconCircleCheck,
  IconLoader2,
} from '@tabler/icons-vue'
import { extractApiError, sendContact } from '@/api'
import { useAuth } from '@/stores/useAuth'
import { useUser } from '@/stores/useUser'

const route = useRoute()
const router = useRouter()
const auth = useAuth()
const userStore = useUser()

const form = ref({
  email: typeof route.query.email === 'string'
    ? route.query.email
    : (auth.isAuthed && userStore.me?.email ? userStore.me.email : ''),
  name: typeof route.query.name === 'string'
    ? route.query.name
    : (auth.isAuthed && userStore.me?.nickname ? userStore.me.nickname : ''),
  subject: 'general',
  message: '',
})

watch(
  () => userStore.me,
  (me) => {
    if (!auth.isAuthed || !me) return
    if (!form.value.email && me.email) form.value.email = me.email
    if (!form.value.name && me.nickname) form.value.name = me.nickname
  },
  { immediate: true },
)
const sending = ref(false)
const submitted = ref(false)
const successMessage = ref('')
const err = ref('')

const subjects = [
  { value: 'general', label: 'ご意見・ご要望' },
  { value: 'bug', label: '不具合の報告' },
  { value: 'billing', label: '決済/課金について' },
  { value: 'other', label: 'その他' },
]

const messageLength = computed(() => form.value.message.length)

const canSubmit = computed(() =>
  Boolean(form.value.email && form.value.name && form.value.message) && !sending.value,
)

const returnTarget = computed(() => (auth.isAuthed ? '/search' : '/home'))
const returnLabel = computed(() => (auth.isAuthed ? 'お相手を探すに戻る' : 'トップページへ戻る'))

function goBack() {
  if (window.history.length > 1) {
    router.back()
  } else {
    router.push(auth.isAuthed ? '/mypage' : '/home')
  }
}

function resetToForm() {
  submitted.value = false
  successMessage.value = ''
  err.value = ''
}

async function submit() {
  if (!canSubmit.value || sending.value) return
  sending.value = true
  err.value = ''
  successMessage.value = ''
  try {
    const result = await sendContact({ ...form.value })
    successMessage.value = result.receipt_sent
      ? 'ご入力のメールアドレスに受付控えをお送りしました。通常2〜3営業日以内にご返信いたします。'
      : 'お問い合わせを受け付けました。通常2〜3営業日以内にご返信いたします。'
    form.value.message = ''
    submitted.value = true
  } catch (e) {
    err.value = extractApiError(e, '送信に失敗しました。時間をおいて再度お試しください。')
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <div class="contact-page">
    <header class="contact-topbar">
      <button type="button" class="contact-topbar__back" aria-label="戻る" @click="goBack">
        <IconChevronLeft :size="22" :stroke-width="2" aria-hidden="true" />
      </button>
      <h1 class="contact-topbar__title">お問い合わせ</h1>
      <span class="contact-topbar__spacer" aria-hidden="true" />
    </header>

    <div class="contact-body">
      <!-- 送信完了カード -->
      <section v-if="submitted" class="contact-done-card" role="status">
        <span class="contact-done-card__icon" aria-hidden="true">
          <IconCircleCheck :size="36" :stroke-width="1.75" />
        </span>
        <h2 class="contact-done-card__title">お問い合わせを受け付けました</h2>
        <p class="contact-done-card__desc">{{ successMessage }}</p>

        <div class="contact-done-card__actions">
          <router-link :to="returnTarget" class="contact-submit">
            {{ returnLabel }}
          </router-link>
          <button type="button" class="contact-ghost-btn" @click="resetToForm">
            続けて別のお問い合わせを送る
          </button>
        </div>
      </section>

      <!-- お問い合わせフォーム -->
      <template v-else>
        <p class="contact-lead">
          ご質問・ご要望などお気軽にお寄せください。通常2〜3営業日以内にご返信いたします。
        </p>

        <section class="contact-card">
          <div v-if="err" class="contact-notice contact-notice--error" role="alert">
            <IconAlertCircle :size="18" :stroke-width="1.75" class="contact-notice__icon" aria-hidden="true" />
            <span>{{ err }}</span>
          </div>

          <form class="contact-form" @submit.prevent="submit">
            <div class="contact-field">
              <label for="c-name" class="contact-label">
                <span>お名前（ニックネーム可）</span>
                <span class="contact-req">必須</span>
              </label>
              <input
                id="c-name"
                v-model.trim="form.name"
                type="text"
                maxlength="100"
                autocomplete="name"
                class="contact-input"
                placeholder="山田 太郎"
                required
              />
            </div>

            <div class="contact-field">
              <label for="c-email" class="contact-label">
                <span>メールアドレス</span>
                <span class="contact-req">必須</span>
              </label>
              <input
                id="c-email"
                v-model.trim="form.email"
                type="email"
                inputmode="email"
                autocomplete="email"
                class="contact-input"
                placeholder="user@example.com"
                required
              />
            </div>

            <fieldset class="contact-field contact-fieldset">
              <legend class="contact-label">
                <span>お問い合わせ種別</span>
                <span class="contact-req">必須</span>
              </legend>
              <div class="contact-chips">
                <template v-for="s in subjects" :key="s.value">
                  <input
                    :id="`subject-${s.value}`"
                    v-model="form.subject"
                    class="contact-chip-input"
                    type="radio"
                    name="subject"
                    :value="s.value"
                  />
                  <label class="contact-chip" :for="`subject-${s.value}`">
                    <IconCheck
                      v-if="form.subject === s.value"
                      :size="15"
                      :stroke-width="2.5"
                      aria-hidden="true"
                    />
                    <span>{{ s.label }}</span>
                  </label>
                </template>
              </div>
            </fieldset>

            <div class="contact-field">
              <div class="contact-label-row">
                <label for="c-msg" class="contact-label">
                  <span>お問い合わせ内容</span>
                  <span class="contact-req">必須</span>
                </label>
                <span class="contact-counter tabular-nums">{{ messageLength }} / 2000</span>
              </div>
              <textarea
                id="c-msg"
                v-model.trim="form.message"
                maxlength="2000"
                rows="6"
                class="contact-textarea"
                placeholder="お問い合わせ内容をご記入ください"
                required
              />
            </div>

            <button type="submit" class="contact-submit" :disabled="!canSubmit" :aria-busy="sending">
              <IconLoader2
                v-if="sending"
                :size="18"
                :stroke-width="2"
                class="contact-spin"
                aria-hidden="true"
              />
              <span>{{ sending ? '送信中…' : '送信する' }}</span>
            </button>
          </form>
        </section>
      </template>
    </div>
  </div>
</template>
