<!-- src/views/Chats.vue -->
<script setup>
import { ref, onMounted } from 'vue'
import { fetchChats } from '@/api'
import { useUnread } from '@/stores/useUnread'
import Avatar from '@/components/Avatar.vue'

const unread = useUnread()

const loading = ref(true)
const err = ref('')
const threads = ref([])
const page = ref(1)
const hasNext = ref(false)

const partner = (t) => t.partner || t.user || {}

async function load(p = 1) {
  loading.value = true
  err.value = ''
  try {
    const data = await fetchChats(p)
    const rows = Array.isArray(data) ? data : (data.results || data.items || [])
    rows.sort((a, b) => {
      const at = new Date(a.updated_at || a.last_message?.created_at || 0)
      const bt = new Date(b.updated_at || b.last_message?.created_at || 0)
      return bt - at
    })
    threads.value = p === 1 ? rows : [...threads.value, ...rows]
    hasNext.value = !!data?.next
    page.value = p
  } catch (e) {
    err.value = '読み込みに失敗しました'
    console.error('[Chats]', e?.response?.status, e?.response?.data || e)
  } finally {
    loading.value = false
  }
}

function more(){ if (hasNext.value) load(page.value + 1) }

onMounted(async () => {
  await unread.refresh()
  await load(1)
})
</script>

<template>
  <div class="wrap">
    <div class="head-set">
      <h2>MESSAGE</h2>
      <h3>メッセージ</h3>
    </div>

    <div v-if="loading" class="text-center py-5">
      <div class="spinner-border" role="status"></div>
    </div>
    <div v-else-if="err" class="alert alert-danger">{{ err }}</div>
    <div v-else-if="threads.length === 0" class="text-center text-muted py-5">
      出会いはすぐそこに。
    </div>

    <div v-else class="d-flex flex-column gap-3">
      <router-link
        v-for="t in threads"
        :key="partner(t).id"
        class="position-relative"
        :to="{ name: 'chat-room', params: { uid: partner(t).id } }"
      >
        <div class="d-flex align-items-center gap-3">
          <div class="flex-shrink-0">
            <Avatar :src="$avatar.user(partner(t))" :size="44" />
          </div>

          <div class="flex-grow-1 thread-summary">
            <div
              class="name"
              :class="{'fw-bold': unread.of(partner(t).id)}"
            >
              {{ partner(t).nickname || partner(t).username || '???' }}
            </div>
            <div
              class="text-muted small text-truncate"
              :class="{'fw-bold': unread.of(partner(t).id)}"
            >
              {{ t.last_message?.text || t.preview || '…' }}
            </div>
          </div>

          <div class="text-end flex-shrink-0">
            <small class="text-nowrap text-muted d-block">
              {{ (t.updated_at || t.last_message?.created_at || '').slice(0,16).replace('T',' ') }}
            </small>
            <span
              v-if="unread.of(partner(t).id)"
              class="badge bg-danger mt-1"
            >
              {{ unread.of(partner(t).id) > 99 ? '99+' : unread.of(partner(t).id) }}
            </span>
          </div>
        </div>
      </router-link>

      <div class="text-center mt-3" v-if="hasNext">
        <button class="btn btn-outline-primary" @click="more">もっと見る</button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.thread-summary { min-width: 0; }
</style>
