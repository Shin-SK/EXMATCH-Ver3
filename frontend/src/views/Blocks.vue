<script setup>
import { onMounted, ref } from 'vue'
import { api } from '@/api'
import Avatar from '@/components/Avatar.vue'

const blocked = ref([])
const loading = ref(true)
const error = ref('')
const busyId = ref(null)
const page = ref(1)
const hasNext = ref(false)

async function load(nextPage = 1) {
  loading.value = true
  error.value = ''
  try {
    const { data } = await api.get('blocks/', { params: { page: nextPage } })
    blocked.value = nextPage === 1 ? data.results : [...blocked.value, ...data.results]
    hasNext.value = Boolean(data.next)
    page.value = nextPage
  } catch {
    error.value = '一覧を読み込めませんでした。'
  } finally {
    loading.value = false
  }
}

async function unblock(user) {
  busyId.value = user.id
  error.value = ''
  try {
    await api.delete(`block/${user.id}/toggle/`)
    await load()
  } catch {
    error.value = 'ブロックを解除できませんでした。もう一度お試しください。'
  } finally {
    busyId.value = null
  }
}

onMounted(() => load())
</script>

<template>
  <section class="py-3">
    <div class="head-set">
      <h2>BLOCK</h2>
      <h3>ブロックした相手</h3>
    </div>
    <p v-if="error" role="alert" class="alert alert-danger">{{ error }}</p>
    <p v-if="loading" role="status" class="text-center py-4">読み込み中…</p>
    <p v-else-if="!blocked.length && !error" class="text-center text-muted py-4">ブロックしている相手はいません。</p>
    <ul v-if="blocked.length" class="list-group">
      <li v-for="entry in blocked" :key="entry.user.id" class="list-group-item d-flex align-items-center gap-3">
        <Avatar :src="$avatar.user(entry.user)" :size="40" />
        <span class="flex-grow-1">{{ entry.user.nickname || 'プロフィール未設定' }}</span>
        <button type="button" class="btn btn-sm btn-outline-primary text-nowrap"
                :disabled="busyId !== null" @click="unblock(entry.user)">解除</button>
      </li>
    </ul>
    <button v-if="hasNext" type="button" class="btn btn-outline-primary mt-3"
            :disabled="loading" @click="load(page + 1)">もっと見る</button>
  </section>
</template>
