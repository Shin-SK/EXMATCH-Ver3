<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '@/api'

const route = useRoute()
const status = ref('unknown')
const checking = ref(false)
const sessionId = computed(() => typeof route.query.session_id === 'string' ? route.query.session_id : '')
const heading = computed(() => ({
  paid: 'お支払いを確認しました',
  pending: 'お支払いを確認中です',
  error: 'お支払い状況を確認できませんでした',
  unknown: 'マイページでお支払い状況をご確認ください',
})[status.value])

async function checkPayment() {
  if (!sessionId.value || checking.value) return
  checking.value = true
  try {
    const { data } = await api.get('payments/status/', { params: { session_id: sessionId.value } })
    status.value = data.status
  } catch {
    status.value = 'error'
  } finally {
    checking.value = false
  }
}

onMounted(checkPayment)
</script>

<template>
  <div class="container py-5 text-center">
    <div class="head-set">
      <h2>PLAN</h2>
      <h3>決済の確認</h3>
    </div>
    <p role="status" class="h5 my-3">{{ checking ? '確認しています…' : heading }}</p>
    <p v-if="status === 'pending'">決済後、プランが反映されるまで少し時間がかかることがあります。</p>
    <div class="d-flex flex-wrap justify-content-center gap-2 mt-3">
      <button v-if="sessionId && status !== 'paid'" class="btn btn-outline-primary"
              :disabled="checking" @click="checkPayment">再確認</button>
      <router-link class="btn btn-primary" :to="{ name: 'mypage' }">マイページへ</router-link>
    </div>
  </div>
</template>
