<!-- src/views/Chats.vue -->
<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import dayjs from 'dayjs'
import 'dayjs/locale/ja'
import { IconChevronRight, IconCrown, IconLoader2, IconMessages } from '@tabler/icons-vue'
import { fetchChats } from '@/api'
import Avatar from '@/components/Avatar.vue'
import StateFeedback from '@/components/StateFeedback.vue'
import { usePagedList } from '@/composables/usePagedList'
import { useUnread } from '@/stores/useUnread'
import { useUser } from '@/stores/useUser'
import { shouldBlurProfilePhoto } from '@/utils/unlockStage'

dayjs.locale('ja')

const router = useRouter()
const unread = useUnread()
const userStore = useUser()

const partner = (t) => t?.partner || t?.user || {}

const paged = usePagedList(
  (pageNum) => fetchChats(pageNum),
  {
    getKey: (t) => partner(t).id,
    errorMessage: 'メッセージ一覧の読み込みに失敗しました。通信環境をご確認のうえ再試行してください。',
  },
)

const initialized = ref(false)

const sortedThreads = computed(() => {
  return [...paged.items.value].sort((a, b) => {
    const at = new Date(a?.updated_at || a?.last_message?.created_at || 0).getTime()
    const bt = new Date(b?.updated_at || b?.last_message?.created_at || 0).getTime()
    return bt - at
  })
})

const viewFeedbackState = computed(() => {
  if (!initialized.value) return 'loading'
  return paged.feedbackState.value
})

function unreadCount(t) {
  return unread.of(partner(t).id) || 0
}

function isPartnerBlurred(t) {
  return shouldBlurProfilePhoto(partner(t), userStore.me)
}

function formatThreadTime(raw) {
  if (!raw) return ''
  const d = dayjs(raw)
  if (!d.isValid()) return ''
  const now = dayjs()
  if (d.isSame(now, 'day')) return d.format('HH:mm')
  if (d.isSame(now, 'year')) return d.format('M/D')
  return d.format('YYYY/M/D')
}

async function initLoad() {
  try {
    await Promise.all([
      unread.refresh().catch(() => {}),
      paged.load(1),
    ])
  } finally {
    initialized.value = true
  }
}

onMounted(initLoad)
</script>

<template>
  <div class="chats-page">
    <header class="chats-header">
      <div class="chats-header__title-group">
        <h1 class="chats-header__title">メッセージ</h1>
        <span
          v-if="initialized && !paged.loading.value && !paged.error.value && sortedThreads.length > 0"
          class="chats-header__count tabular-nums"
        >
          {{ paged.totalCount.value }}件
        </span>
      </div>
    </header>

    <StateFeedback
      v-if="viewFeedbackState === 'loading'"
      state="loading"
      variant="skeleton-list"
      :skeleton-count="5"
      title="メッセージを読み込んでいます…"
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
      :icon="IconMessages"
      title="まだメッセージはありません"
      message="お相手とマッチが成立すると、ここからトークを始められます。"
      action-label="お相手を探す"
      @action="router.push({ name: 'search' })"
    />

    <template v-else>
      <div class="chats-list-card" role="list" aria-label="メッセージ一覧">
        <router-link
          v-for="t in sortedThreads"
          :key="partner(t).id"
          role="listitem"
          class="chat-thread"
          :class="{
            'is-unread': unreadCount(t) > 0,
            'is-gold': partner(t).trust_tier === 'gold',
          }"
          :to="{ name: 'chat-room', params: { uid: partner(t).id } }"
        >
          <div class="chat-thread__avatar" :class="{ 'is-blurred': isPartnerBlurred(t) }">
            <Avatar
              :src="$avatar.user(partner(t))"
              :alt="partner(t).nickname || partner(t).username || 'ユーザー'"
              :size="50"
              :trust-tier="partner(t).trust_tier || 'none'"
            />
          </div>

          <div class="chat-thread__body">
            <div class="chat-thread__top">
              <div class="chat-thread__name-group">
                <span class="chat-thread__name">
                  {{ partner(t).nickname || partner(t).username || '未設定' }}
                </span>
                <span
                  v-if="partner(t).trust_tier === 'gold'"
                  class="chat-thread__gold-pill"
                  :title="partner(t).trust_label || '独身証明・フル確認済'"
                >
                  <IconCrown :size="12" :stroke-width="2" aria-hidden="true" />
                  <span>ゴールド</span>
                </span>
              </div>
              <time
                v-if="t.updated_at || t.last_message?.created_at"
                class="chat-thread__time tabular-nums"
                :datetime="t.updated_at || t.last_message?.created_at"
              >
                {{ formatThreadTime(t.updated_at || t.last_message?.created_at) }}
              </time>
            </div>

            <div class="chat-thread__bottom">
              <p class="chat-thread__preview">
                {{ t.last_message?.text || t.preview || 'メッセージはまだありません' }}
              </p>
              <span
                v-if="unreadCount(t) > 0"
                class="chat-thread__badge tabular-nums"
                :aria-label="`未読 ${unreadCount(t)}件`"
              >
                {{ unreadCount(t) > 99 ? '99+' : unreadCount(t) }}
              </span>
              <IconChevronRight
                v-else
                :size="16"
                :stroke-width="1.75"
                class="chat-thread__chevron"
                aria-hidden="true"
              />
            </div>
          </div>
        </router-link>
      </div>

      <div v-if="paged.hasNext.value || paged.error.value" class="chats-more-wrap">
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
          class="chats-more-btn"
          :disabled="paged.loadingMore.value"
          @click="paged.loadMore()"
        >
          <IconLoader2
            v-if="paged.loadingMore.value"
            :size="18"
            :stroke-width="2"
            class="chat-spin"
            aria-hidden="true"
          />
          <span>{{ paged.loadingMore.value ? '読み込み中…' : 'もっと見る' }}</span>
        </button>
      </div>
    </template>
  </div>
</template>
