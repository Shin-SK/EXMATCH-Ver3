<!-- src/views/Blocks.vue -->
<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  IconBan,
  IconChevronLeft,
  IconLoader2,
  IconUser,
} from '@tabler/icons-vue'
import { api } from '@/api'
import ConfirmSheet from '@/components/ConfirmSheet.vue'
import StateFeedback from '@/components/StateFeedback.vue'
import { usePagedList } from '@/composables/usePagedList'
import { useUser } from '@/stores/useUser'
import { pickUser } from '@/utils/pickAvatar'
import { shouldBlurProfilePhoto } from '@/utils/unlockStage'

const router = useRouter()
const userStore = useUser()

const initialized = ref(false)
const failedImgIds = ref(new Set())

const paged = usePagedList(
  (pageNum) => api.get('blocks/', { params: { page: pageNum } }).then((r) => r.data),
  {
    getKey: (entry) => entry?.user?.id,
    errorMessage: 'ブロック一覧を読み込めませんでした。通信環境をご確認のうえ再試行してください。',
  },
)

const viewFeedbackState = computed(() => {
  if (!initialized.value) return 'loading'
  return paged.feedbackState.value
})

const confirmTarget = ref(null)
const confirmOpen = ref(false)
const unblocking = ref(false)

const noticeSheet = reactive({
  open: false,
  title: '',
  message: '',
  tone: 'danger',
})

function userName(user) {
  return user?.nickname || 'プロフィール未設定'
}

function userPhoto(user) {
  if (!user?.id || failedImgIds.value.has(user.id)) return ''
  return pickUser(user)
}

function markImgFailed(uid) {
  if (!uid) return
  failedImgIds.value = new Set([...failedImgIds.value, uid])
}

function isUserBlurred(user) {
  return shouldBlurProfilePhoto(user, userStore.me)
}

function requestUnblock(user) {
  confirmTarget.value = user
  confirmOpen.value = true
}

async function confirmUnblock() {
  const user = confirmTarget.value
  if (!user?.id || unblocking.value) return
  unblocking.value = true
  try {
    await api.delete(`block/${user.id}/toggle/`)
    paged.removeItem((entry) => entry?.user?.id === user.id)
    confirmOpen.value = false
    confirmTarget.value = null
  } catch {
    confirmOpen.value = false
    noticeSheet.title = 'ブロックを解除できませんでした'
    noticeSheet.message = '通信環境をご確認のうえ、もう一度お試しください。'
    noticeSheet.tone = 'danger'
    noticeSheet.open = true
  } finally {
    unblocking.value = false
  }
}

function goBack() {
  if (window.history.length > 1) {
    router.back()
  } else {
    router.push({ name: 'mypage' })
  }
}

onMounted(async () => {
  try {
    await paged.refresh()
  } finally {
    initialized.value = true
  }
})
</script>

<template>
  <section class="ml-page" aria-label="ブロックした相手一覧">
    <header class="ml-header">
      <button type="button" class="ml-back-btn" aria-label="戻る" @click="goBack">
        <IconChevronLeft :size="22" :stroke-width="1.75" aria-hidden="true" />
      </button>
      <div class="ml-header__title-group">
        <h1 class="ml-header__title">ブロックした相手</h1>
        <span
          v-if="initialized && !paged.loading.value && !paged.error.value"
          class="ml-header__count tabular-nums"
        >
          {{ paged.totalCount.value }}人
        </span>
      </div>
    </header>

    <StateFeedback
      v-if="viewFeedbackState === 'loading'"
      state="loading"
      variant="skeleton-list"
      :skeleton-count="4"
      title="ブロック一覧を読み込んでいます…"
    />

    <StateFeedback
      v-else-if="viewFeedbackState === 'error'"
      state="error"
      title="読み込みに失敗しました"
      :message="paged.error.value"
      @retry="paged.retry()"
    />

    <StateFeedback
      v-else-if="viewFeedbackState === 'empty'"
      state="empty"
      title="ブロックしている相手はいません"
      message="安心してお相手探しを楽しめます。"
      action-label="お相手を探す"
      :icon="IconBan"
      @action="router.push({ name: 'search' })"
    />

    <template v-else>
      <ul class="ml-list">
        <li v-for="entry in paged.items.value" :key="entry.user.id" class="ml-row">
          <span class="ml-avatar-frame" :class="{ 'photo-blurred-wrap': isUserBlurred(entry.user) }">
            <img
              v-if="userPhoto(entry.user)"
              :src="userPhoto(entry.user)"
              :alt="`${userName(entry.user)}さんのプロフィール写真`"
              class="ml-avatar-img"
              :class="{ 'photo-blurred-img': isUserBlurred(entry.user) }"
              loading="lazy"
              @error="markImgFailed(entry.user.id)"
            />
            <span v-else class="ml-avatar-placeholder" aria-hidden="true">
              <IconUser :size="24" :stroke-width="1.5" />
            </span>
          </span>

          <div class="ml-row-main">
            <span class="ml-row-name">{{ userName(entry.user) }}</span>
          </div>

          <div class="ml-row-actions">
            <button
              type="button"
              class="ml-btn-secondary"
              :disabled="unblocking"
              @click="requestUnblock(entry.user)"
            >
              解除
            </button>
          </div>
        </li>
      </ul>

      <div v-if="paged.hasNext.value || paged.error.value" class="ml-more-wrap">
        <StateFeedback
          v-if="paged.error.value"
          state="error"
          variant="compact"
          :message="paged.error.value"
          @retry="paged.retry()"
        />
        <button
          v-if="paged.hasNext.value"
          type="button"
          class="ml-more-btn"
          :disabled="paged.loadingMore.value"
          @click="paged.loadMore()"
        >
          <IconLoader2 v-if="paged.loadingMore.value" :size="18" :stroke-width="2" class="ml-spin" aria-hidden="true" />
          <span>{{ paged.loadingMore.value ? '読み込み中…' : 'もっと見る' }}</span>
        </button>
      </div>
    </template>

    <!-- ブロック解除確認シート -->
    <ConfirmSheet
      v-model="confirmOpen"
      tone="primary"
      title="ブロックを解除しますか？"
      :message="confirmTarget ? `${userName(confirmTarget)}さんのブロックを解除すると、検索結果などに再び表示されるようになります。` : ''"
      confirm-label="ブロックを解除する"
      cancel-label="キャンセル"
      :loading="unblocking"
      :close-on-confirm="false"
      @confirm="confirmUnblock"
    />

    <!-- エラー通知シート -->
    <ConfirmSheet
      v-model="noticeSheet.open"
      mode="alert"
      :tone="noticeSheet.tone"
      :title="noticeSheet.title"
      :message="noticeSheet.message"
      confirm-label="閉じる"
    />
  </section>
</template>
