<!-- src/views/PlanSuccess.vue -->
<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import {
  IconAlertCircle,
  IconCircleCheck,
  IconClock,
  IconInfoCircle,
  IconLoader2,
  IconRefresh,
} from '@tabler/icons-vue'
import { api } from '@/api'
import { useUser } from '@/stores/useUser'

const route = useRoute()
const userStore = useUser()
const status = ref('unknown')
const checking = ref(false)

const sessionId = computed(() =>
  typeof route.query.session_id === 'string' ? route.query.session_id : '',
)

const heading = computed(() => ({
  paid: 'お支払いを確認しました',
  pending: 'お支払いを確認中です',
  error: 'お支払い状況を確認できませんでした',
  unknown: 'マイページでお支払い状況をご確認ください',
})[status.value])

const description = computed(() => ({
  paid: 'スタンダードプランのご利用ありがとうございます。マイページよりご利用状況をご確認いただけます。',
  pending: '決済後、プランが反映されるまで少し時間がかかることがあります。しばらくしてから再確認をお試しください。',
  error: '一時的な通信エラーの可能性があります。時間をおいて再確認いただくか、マイページをご確認ください。',
  unknown: '決済の反映状況はマイページからいつでもご確認いただけます。',
})[status.value])

const statusTone = computed(() => {
  if (checking.value) return 'primary'
  if (status.value === 'paid') return 'success'
  if (status.value === 'pending') return 'warning'
  if (status.value === 'error') return 'danger'
  return 'primary'
})

async function checkPayment() {
  if (!sessionId.value || checking.value) return
  checking.value = true
  try {
    const { data } = await api.get('payments/status/', {
      params: { session_id: sessionId.value },
    })
    status.value = data.status
    if (data.status === 'paid') {
      await userStore.fetchMe().catch(() => {})
    }
  } catch {
    status.value = 'error'
  } finally {
    checking.value = false
  }
}

onMounted(checkPayment)
</script>

<template>
  <div class="plan-success-page">
    <section class="plan-success-card" aria-labelledby="plan-success-heading">
      <div
        class="plan-success-card__icon"
        :class="`plan-success-card__icon--${statusTone}`"
        aria-hidden="true"
      >
        <IconLoader2 v-if="checking" :size="28" :stroke-width="1.75" class="plan-spin" />
        <IconCircleCheck v-else-if="status === 'paid'" :size="28" :stroke-width="1.75" />
        <IconClock v-else-if="status === 'pending'" :size="28" :stroke-width="1.75" />
        <IconAlertCircle v-else-if="status === 'error'" :size="28" :stroke-width="1.75" />
        <IconInfoCircle v-else :size="28" :stroke-width="1.75" />
      </div>

      <h1 id="plan-success-heading" role="status" class="plan-success-card__title">
        {{ checking ? '確認しています…' : heading }}
      </h1>

      <p v-if="!checking" class="plan-success-card__desc">
        {{ description }}
      </p>

      <div class="plan-success-card__actions">
        <router-link class="plan-submit-btn" :to="{ name: 'mypage' }">
          マイページへ
        </router-link>

        <button
          v-if="sessionId && status !== 'paid'"
          type="button"
          class="plan-secondary-btn"
          :disabled="checking"
          @click="checkPayment"
        >
          <IconRefresh :size="18" :stroke-width="1.75" aria-hidden="true" />
          <span>再確認する</span>
        </button>
      </div>
    </section>
  </div>
</template>
