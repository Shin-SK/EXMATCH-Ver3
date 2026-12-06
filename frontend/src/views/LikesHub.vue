<!-- src/views/LikesHub.vue -->
<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  IconCrown,
  IconHeart,
  IconHeartHandshake,
  IconLoader2,
  IconLock,
  IconMessageCircle,
  IconSearch,
  IconUserOff,
} from '@tabler/icons-vue'
import {
  fetchLikesReceived,
  fetchLikesSent,
  fetchMatches,
  unmatchUser,
} from '@/api'
import Avatar from '@/components/Avatar.vue'
import ConfirmSheet from '@/components/ConfirmSheet.vue'
import StateFeedback from '@/components/StateFeedback.vue'
import UnlockSheet from '@/components/UnlockSheet.vue'
import UserCardMini from '@/components/UserCardMini.vue'
import { usePagedList } from '@/composables/usePagedList'
import { useUnread } from '@/stores/useUnread'
import { useUser } from '@/stores/useUser'
import { shouldBlurProfilePhoto } from '@/utils/unlockStage'

const VALID_TABS = new Set(['received', 'sent', 'matches'])

const props = defineProps({
  initialTab: { type: String, default: '' },
})

const route = useRoute()
const router = useRouter()
const unread = useUnread()
const userStore = useUser()

function resolveTabFromRoute() {
  const candidates = [
    typeof route.query?.tab === 'string' ? route.query.tab : '',
    typeof props.initialTab === 'string' ? props.initialTab : '',
    typeof route.meta?.tab === 'string' ? route.meta.tab : '',
  ]
  for (const cand of candidates) {
    if (VALID_TABS.has(cand)) return cand
  }
  return 'received'
}

const activeTab = ref(resolveTabFromRoute())

const initialized = reactive({
  received: false,
  sent: false,
  matches: false,
})

const receivedPaged = usePagedList((pageNum) => fetchLikesReceived(pageNum), {
  getKey: (it) => it?.id,
  errorMessage: 'もらったいいねの読み込みに失敗しました。通信環境をご確認のうえ再試行してください。',
})

const sentPaged = usePagedList((pageNum) => fetchLikesSent(pageNum), {
  getKey: (it) => it?.id,
  errorMessage: '送ったいいねの読み込みに失敗しました。通信環境をご確認のうえ再試行してください。',
})

const matchesPaged = usePagedList((pageNum) => fetchMatches(pageNum), {
  getKey: (m) => m?.id,
  errorMessage: 'マッチ一覧の読み込みに失敗しました。通信環境をご確認のうえ再試行してください。',
})

const partner = (m) => m?.partner || m?.user || {}

const receivedFeedback = computed(() =>
  initialized.received ? receivedPaged.feedbackState.value : 'loading',
)
const sentFeedback = computed(() =>
  initialized.sent ? sentPaged.feedbackState.value : 'loading',
)
const matchesFeedback = computed(() =>
  initialized.matches ? matchesPaged.feedbackState.value : 'loading',
)

const activeHeaderCount = computed(() => {
  if (activeTab.value === 'received') {
    if (!initialized.received || receivedPaged.loading.value || receivedPaged.error.value) return ''
    return `${receivedPaged.totalCount.value}件`
  }
  if (activeTab.value === 'sent') {
    if (!initialized.sent || sentPaged.loading.value || sentPaged.error.value) return ''
    return `${sentPaged.totalCount.value}件`
  }
  if (!initialized.matches || matchesPaged.loading.value || matchesPaged.error.value) return ''
  return `${matchesPaged.totalCount.value}人`
})

const unlockSheetOpen = ref(false)
const unlockFeature = ref('photo')

function openUnlockSheet(feature = 'photo') {
  unlockFeature.value = feature
  unlockSheetOpen.value = true
}

const confirmTarget = ref(null)
const confirmOpen = ref(false)
const unmatching = ref(false)

const noticeSheet = reactive({
  open: false,
  title: '',
  message: '',
  tone: 'danger',
})

function partnerName(m) {
  const u = partner(m)
  return u.nickname || u.username || '会員'
}

function isPartnerBlurred(m) {
  return shouldBlurProfilePhoto(partner(m), userStore.me)
}

function formatShortMatchDate(iso) {
  if (!iso) return ''
  const match = String(iso).match(/^(\d{4})-(\d{2})-(\d{2})/)
  if (match) return `${match[2]}/${match[3]} マッチ`
  return String(iso).slice(0, 10)
}

function formatFullDateTime(iso) {
  if (!iso) return ''
  const match = String(iso).match(/^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})/)
  if (match) return `${match[1]}/${match[2]}/${match[3]} ${match[4]}:${match[5]}`
  return String(iso).slice(0, 16).replace('T', ' ')
}

function toChat(uid) {
  router.push(`/chats/${uid}`)
}

function requestUnmatch(m) {
  confirmTarget.value = m
  confirmOpen.value = true
}

async function confirmUnmatch() {
  const target = confirmTarget.value
  const uid = partner(target).id
  if (!uid || unmatching.value) return
  unmatching.value = true
  try {
    await unmatchUser(uid)
    matchesPaged.removeItem((r) => partner(r).id === uid)
    confirmOpen.value = false
    confirmTarget.value = null
  } catch (e) {
    confirmOpen.value = false
    noticeSheet.title = 'マッチを解除できませんでした'
    noticeSheet.message = '通信環境をご確認のうえ、もう一度お試しください。'
    noticeSheet.tone = 'danger'
    noticeSheet.open = true
    console.error('[LikesHub:Unmatch]', e?.response?.status, e?.response?.data || e)
  } finally {
    unmatching.value = false
  }
}

async function loadTab(tab) {
  if (tab === 'received') {
    try {
      await receivedPaged.refresh()
    } finally {
      initialized.received = true
    }
    return
  }
  if (tab === 'sent') {
    try {
      await sentPaged.refresh()
    } finally {
      initialized.sent = true
    }
    return
  }
  try {
    await Promise.all([
      unread.refresh().catch(() => {}),
      matchesPaged.refresh(),
    ])
  } finally {
    initialized.matches = true
  }
}

function selectTab(tab) {
  if (!VALID_TABS.has(tab)) return
  activeTab.value = tab
  if (!initialized[tab]) {
    loadTab(tab)
  }
  const targetQuery = tab === 'received' ? {} : { tab }
  if (route.path === '/likes') {
    router.replace({ path: '/likes', query: targetQuery }).catch(() => {})
  } else {
    router.replace({ path: '/likes', query: targetQuery }).catch(() => {})
  }
}

watch(
  () => [props.initialTab, route.query?.tab, route.meta?.tab],
  () => {
    const nextTab = resolveTabFromRoute()
    if (nextTab !== activeTab.value) {
      activeTab.value = nextTab
    }
    if (!initialized[nextTab]) {
      loadTab(nextTab)
    }
  },
)

onMounted(async () => {
  await Promise.all([
    loadTab('received'),
    loadTab('sent'),
    loadTab('matches'),
  ])
})
</script>

<template>
  <section class="likes-hub" aria-label="いいね・マッチ">
    <header class="likes-hub__header">
      <div class="likes-hub__title-group">
        <h1 class="likes-hub__title">いいね</h1>
        <span v-if="activeHeaderCount" class="likes-hub__count tabular-nums">
          {{ activeHeaderCount }}
        </span>
      </div>
    </header>

    <!-- 3セグメントタブ（スティッキー配置・ラベル＋件数ピルで375px余裕幅） -->
    <div class="likes-hub__tabs-wrap">
      <div class="likes-hub__tabs" role="tablist" aria-label="いいね・マッチ切替">
        <button
          id="likes-tab-received"
          type="button"
          role="tab"
          class="likes-hub__tab"
          :class="{ 'is-active': activeTab === 'received' }"
          :aria-selected="activeTab === 'received'"
          aria-controls="likes-panel-received"
          @click="selectTab('received')"
        >
          <span>もらった</span>
          <span
            v-if="initialized.received && receivedPaged.totalCount.value > 0"
            class="likes-hub__tab-badge tabular-nums"
          >
            {{ receivedPaged.totalCount.value > 99 ? '99+' : receivedPaged.totalCount.value }}
          </span>
        </button>

        <button
          id="likes-tab-sent"
          type="button"
          role="tab"
          class="likes-hub__tab"
          :class="{ 'is-active': activeTab === 'sent' }"
          :aria-selected="activeTab === 'sent'"
          aria-controls="likes-panel-sent"
          @click="selectTab('sent')"
        >
          <span>送った</span>
          <span
            v-if="initialized.sent && sentPaged.totalCount.value > 0"
            class="likes-hub__tab-badge tabular-nums"
          >
            {{ sentPaged.totalCount.value > 99 ? '99+' : sentPaged.totalCount.value }}
          </span>
        </button>

        <button
          id="likes-tab-matches"
          type="button"
          role="tab"
          class="likes-hub__tab"
          :class="{ 'is-active': activeTab === 'matches' }"
          :aria-selected="activeTab === 'matches'"
          aria-controls="likes-panel-matches"
          @click="selectTab('matches')"
        >
          <span>マッチ</span>
          <span
            v-if="initialized.matches && matchesPaged.totalCount.value > 0"
            class="likes-hub__tab-badge tabular-nums"
          >
            {{ matchesPaged.totalCount.value > 99 ? '99+' : matchesPaged.totalCount.value }}
          </span>
        </button>
      </div>
    </div>

    <!-- タブ1：もらったいいね -->
    <div
      id="likes-panel-received"
      role="tabpanel"
      aria-labelledby="likes-tab-received"
      v-show="activeTab === 'received'"
      class="likes-hub__panel"
    >
      <StateFeedback
        v-if="receivedFeedback === 'loading'"
        state="loading"
        variant="skeleton-mini-cards"
        :skeleton-count="6"
        title="もらったいいねを読み込んでいます…"
      />

      <StateFeedback
        v-else-if="receivedFeedback === 'error'"
        state="error"
        title="読み込みに失敗しました"
        :message="receivedPaged.error.value"
        @retry="receivedPaged.retry()"
      />

      <StateFeedback
        v-else-if="receivedFeedback === 'empty'"
        state="empty"
        title="まだもらったいいねはありません"
        message="プロフィールや写真を充実させると、お相手からいいねが届きやすくなります。"
        action-label="お相手を探す"
        :icon="IconHeart"
        @action="router.push({ name: 'search' })"
      />

      <template v-else>
        <div class="likes-hub__grid">
          <UserCardMini
            v-for="it in receivedPaged.items.value"
            :key="it.id"
            :user="it.from_user"
            :created-at="it.created_at"
            :link-to="`/users/${it.from_user?.id}`"
            @unlock="openUnlockSheet($event.feature)"
          />
        </div>

        <div v-if="receivedPaged.hasNext.value || receivedPaged.error.value" class="likes-hub__more-wrap">
          <StateFeedback
            v-if="receivedPaged.error.value"
            state="error"
            variant="compact"
            :message="receivedPaged.error.value"
            @retry="receivedPaged.retry()"
          />
          <button
            v-if="receivedPaged.hasNext.value"
            type="button"
            class="likes-hub__more-btn"
            :disabled="receivedPaged.loadingMore.value"
            @click="receivedPaged.loadMore()"
          >
            <IconLoader2 v-if="receivedPaged.loadingMore.value" :size="18" :stroke-width="2" class="likes-hub__spin" aria-hidden="true" />
            <span>{{ receivedPaged.loadingMore.value ? '読み込み中…' : 'もっと見る' }}</span>
          </button>
        </div>
      </template>
    </div>

    <!-- タブ2：送ったいいね -->
    <div
      id="likes-panel-sent"
      role="tabpanel"
      aria-labelledby="likes-tab-sent"
      v-show="activeTab === 'sent'"
      class="likes-hub__panel"
    >
      <StateFeedback
        v-if="sentFeedback === 'loading'"
        state="loading"
        variant="skeleton-mini-cards"
        :skeleton-count="6"
        title="送ったいいねを読み込んでいます…"
      />

      <StateFeedback
        v-else-if="sentFeedback === 'error'"
        state="error"
        title="読み込みに失敗しました"
        :message="sentPaged.error.value"
        @retry="sentPaged.retry()"
      />

      <StateFeedback
        v-else-if="sentFeedback === 'empty'"
        state="empty"
        title="まだいいねを送っていません"
        message="気になるお相手を探して、気軽にいいねを送ってみましょう。"
        action-label="お相手を探す"
        :icon="IconSearch"
        @action="router.push({ name: 'search' })"
      />

      <template v-else>
        <div class="likes-hub__grid">
          <UserCardMini
            v-for="it in sentPaged.items.value"
            :key="it.id"
            :user="it.to_user"
            :created-at="it.created_at"
            :link-to="`/users/${it.to_user?.id}`"
            @unlock="openUnlockSheet($event.feature)"
          />
        </div>

        <div v-if="sentPaged.hasNext.value || sentPaged.error.value" class="likes-hub__more-wrap">
          <StateFeedback
            v-if="sentPaged.error.value"
            state="error"
            variant="compact"
            :message="sentPaged.error.value"
            @retry="sentPaged.retry()"
          />
          <button
            v-if="sentPaged.hasNext.value"
            type="button"
            class="likes-hub__more-btn"
            :disabled="sentPaged.loadingMore.value"
            @click="sentPaged.loadMore()"
          >
            <IconLoader2 v-if="sentPaged.loadingMore.value" :size="18" :stroke-width="2" class="likes-hub__spin" aria-hidden="true" />
            <span>{{ sentPaged.loadingMore.value ? '読み込み中…' : 'もっと見る' }}</span>
          </button>
        </div>
      </template>
    </div>

    <!-- タブ3：マッチ -->
    <div
      id="likes-panel-matches"
      role="tabpanel"
      aria-labelledby="likes-tab-matches"
      v-show="activeTab === 'matches'"
      class="likes-hub__panel"
    >
      <StateFeedback
        v-if="matchesFeedback === 'loading'"
        state="loading"
        variant="skeleton-list"
        :skeleton-count="5"
        title="マッチ一覧を読み込んでいます…"
      />

      <StateFeedback
        v-else-if="matchesFeedback === 'error'"
        state="error"
        title="読み込みに失敗しました"
        :message="matchesPaged.error.value"
        @retry="matchesPaged.retry()"
      />

      <StateFeedback
        v-else-if="matchesFeedback === 'empty'"
        state="empty"
        title="まだマッチしたお相手はいません"
        message="気になるお相手にいいねを送って、出会いを見つけましょう。"
        action-label="お相手を探す"
        :icon="IconHeartHandshake"
        @action="router.push({ name: 'search' })"
      />

      <template v-else>
        <ul class="likes-hub__match-list">
          <li v-for="m in matchesPaged.items.value" :key="m.id" class="likes-hub__match-row">
            <button
              v-if="isPartnerBlurred(m)"
              type="button"
              class="likes-hub__avatar-btn is-blurred"
              :aria-label="`${partnerName(m)}さんの写真を鮮明に表示する条件を見る`"
              @click="openUnlockSheet('photo')"
            >
              <Avatar
                :src="$avatar.user(partner(m))"
                :alt="`${partnerName(m)}さんのプロフィール写真`"
                :size="48"
                :trust-tier="partner(m).trust_tier || 'none'"
              />
              <span class="likes-hub__avatar-lock" aria-hidden="true">
                <IconLock :size="12" :stroke-width="2" />
              </span>
            </button>

            <router-link
              v-else
              :to="`/users/${partner(m).id}`"
              class="likes-hub__avatar-link"
              :aria-label="`${partnerName(m)}さんのプロフィールを見る`"
            >
              <Avatar
                :src="$avatar.user(partner(m))"
                :alt="`${partnerName(m)}さんのプロフィール写真`"
                :size="48"
                :trust-tier="partner(m).trust_tier || 'none'"
              />
            </router-link>

            <router-link :to="`/users/${partner(m).id}`" class="likes-hub__match-main">
              <span class="likes-hub__match-name-line">
                <span class="likes-hub__match-name">{{ partnerName(m) }}</span>
                <span v-if="unread.of(partner(m).id)" class="likes-hub__unread-pill tabular-nums">
                  {{ unread.of(partner(m).id) > 99 ? '99+' : unread.of(partner(m).id) }}
                </span>
              </span>
              <span class="likes-hub__match-meta-line">
                <span
                  v-if="partner(m).trust_tier === 'gold'"
                  class="likes-hub__gold-pill"
                  :title="partner(m).trust_label || '独身証明・フル確認済'"
                >
                  <IconCrown :size="11" :stroke-width="2" aria-hidden="true" />
                  <span>ゴールド</span>
                </span>
                <span
                  class="likes-hub__match-meta tabular-nums"
                  :title="formatFullDateTime(m.created_at)"
                >
                  {{ formatShortMatchDate(m.created_at) }}
                </span>
              </span>
            </router-link>

            <div class="likes-hub__match-actions">
              <button
                type="button"
                class="likes-hub__btn-primary"
                :aria-label="`${partnerName(m)}さんとメッセージする`"
                @click="toChat(partner(m).id)"
              >
                <IconMessageCircle :size="16" :stroke-width="1.75" aria-hidden="true" />
                <span>トーク</span>
              </button>
              <button
                type="button"
                class="likes-hub__btn-danger"
                :aria-label="`${partnerName(m)}さんとのマッチを解除する`"
                @click="requestUnmatch(m)"
              >
                <IconUserOff :size="16" :stroke-width="1.75" aria-hidden="true" />
              </button>
            </div>
          </li>
        </ul>

        <div v-if="matchesPaged.hasNext.value || matchesPaged.error.value" class="likes-hub__more-wrap">
          <StateFeedback
            v-if="matchesPaged.error.value"
            state="error"
            variant="compact"
            :message="matchesPaged.error.value"
            @retry="matchesPaged.retry()"
          />
          <button
            v-if="matchesPaged.hasNext.value"
            type="button"
            class="likes-hub__more-btn"
            :disabled="matchesPaged.loadingMore.value"
            @click="matchesPaged.loadMore()"
          >
            <IconLoader2 v-if="matchesPaged.loadingMore.value" :size="18" :stroke-width="2" class="likes-hub__spin" aria-hidden="true" />
            <span>{{ matchesPaged.loadingMore.value ? '読み込み中…' : 'もっと見る' }}</span>
          </button>
        </div>
      </template>
    </div>

    <!-- マッチ解除確認シート -->
    <ConfirmSheet
      v-model="confirmOpen"
      tone="danger"
      title="マッチを解除しますか？"
      :message="confirmTarget ? `${partnerName(confirmTarget)}さんとのマッチを解除します。解除後はチャットができなくなります。` : ''"
      confirm-label="マッチを解除する"
      cancel-label="キャンセル"
      :loading="unmatching"
      :close-on-confirm="false"
      @confirm="confirmUnmatch"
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

    <!-- 段階的機能解放シート -->
    <UnlockSheet v-model="unlockSheetOpen" :feature="unlockFeature" />
  </section>
</template>

<style scoped>
.likes-hub {
  padding: var(--space-4) 0 var(--space-10);
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.likes-hub__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
}

.likes-hub__title-group {
  display: flex;
  align-items: baseline;
  gap: var(--space-2);
  min-width: 0;
}

.likes-hub__title {
  margin: 0;
  font-size: var(--text-xl);
  font-weight: 700;
  line-height: 1.35;
  color: var(--text-primary);
}

.likes-hub__count {
  font-size: var(--text-sm);
  font-weight: 500;
  color: var(--text-muted);
  white-space: nowrap;
}

/* ── Sticky 3-Segment Tabs ── */
.likes-hub__tabs-wrap {
  position: sticky;
  top: 0;
  z-index: var(--z-sticky);
  margin-inline: calc(var(--space-4) * -1);
  padding: var(--space-2) var(--space-4);
  background: var(--bg-canvas);
}

.likes-hub__tabs {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--space-1);
  padding: var(--space-1);
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-pill);
  box-shadow: var(--shadow-card);
}

.likes-hub__tab {
  min-height: var(--tap-min);
  padding: var(--space-2);
  border: 0;
  border-radius: var(--radius-pill);
  background: transparent;
  color: var(--text-secondary);
  font-size: var(--text-md);
  font-weight: 600;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-1);
  white-space: nowrap;
  user-select: none;
  transition: background-color var(--dur-fast) var(--ease-standard),
              color var(--dur-fast) var(--ease-standard);
}

.likes-hub__tab:hover:not(.is-active) {
  background: var(--bg-subtle);
  color: var(--text-primary);
}

.likes-hub__tab.is-active {
  background: var(--brand-primary-soft);
  color: var(--brand-primary);
}

.likes-hub__tab-badge {
  min-width: 18px;
  height: 18px;
  padding: 0 5px;
  border-radius: var(--radius-pill);
  background: var(--bg-subtle);
  color: var(--text-secondary);
  font-size: var(--text-xs);
  font-weight: 700;
  line-height: 18px;
  text-align: center;
}

.likes-hub__tab.is-active .likes-hub__tab-badge {
  background: var(--brand-primary);
  color: var(--text-inverse);
}

.likes-hub__panel {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}

/* ── Likes 2-Column Grid ── */
.likes-hub__grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-3);
}

/* ── Matches List ── */
.likes-hub__match-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.likes-hub__match-row {
  min-height: 76px;
  padding: var(--space-3);
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-card);
  display: flex;
  align-items: center;
  gap: var(--space-3);
}

.likes-hub__avatar-btn,
.likes-hub__avatar-link {
  position: relative;
  min-width: var(--tap-min);
  min-height: var(--tap-min);
  padding: 0;
  border: 0;
  background: transparent;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  text-decoration: none;
  user-select: none;
}

.likes-hub__avatar-btn.is-blurred :deep(img) {
  filter: blur(var(--photo-blur));
  transform: scale(1.1);
}

.likes-hub__avatar-lock {
  position: absolute;
  right: -2px;
  bottom: -2px;
  width: 22px;
  height: 22px;
  border-radius: var(--radius-pill);
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  color: var(--brand-primary);
  box-shadow: var(--shadow-card);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  pointer-events: none;
}

.likes-hub__match-main {
  flex: 1 1 auto;
  min-width: 0;
  min-height: var(--tap-min);
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: var(--space-1);
  color: inherit;
  text-decoration: none;
}

.likes-hub__match-name-line {
  display: flex;
  align-items: center;
  gap: var(--space-1);
  min-width: 0;
}

.likes-hub__match-name {
  flex: 1 1 auto;
  min-width: 0;
  font-size: var(--text-md);
  font-weight: 700;
  line-height: 1.35;
  color: var(--text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.likes-hub__match-meta-line {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-1);
  min-width: 0;
}

.likes-hub__gold-pill {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  padding: 1px 6px;
  border-radius: var(--radius-pill);
  background: var(--trust-gold-soft);
  border: 1px solid var(--trust-gold-border);
  color: var(--trust-gold-text);
  font-size: var(--text-xs);
  font-weight: 600;
  line-height: 1.3;
  white-space: nowrap;
  flex-shrink: 0;
}

.likes-hub__unread-pill {
  min-width: 20px;
  height: 20px;
  padding: 0 6px;
  border-radius: var(--radius-pill);
  background: var(--status-danger);
  color: var(--text-inverse);
  font-size: var(--text-xs);
  font-weight: 700;
  line-height: 20px;
  text-align: center;
  flex-shrink: 0;
}

.likes-hub__match-meta {
  font-size: var(--text-xs);
  line-height: 1.4;
  color: var(--text-muted);
  white-space: nowrap;
}

.likes-hub__match-actions {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  flex-shrink: 0;
}

.likes-hub__btn-primary,
.likes-hub__btn-danger {
  min-height: var(--tap-min);
  min-width: var(--tap-min);
  border-radius: var(--radius-pill);
  font-size: var(--text-sm);
  font-weight: 600;
  line-height: 1.2;
  white-space: nowrap;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-1);
  user-select: none;
  transition: background-color var(--dur-fast) var(--ease-standard),
              border-color var(--dur-fast) var(--ease-standard),
              color var(--dur-fast) var(--ease-standard);
}

.likes-hub__btn-primary {
  padding: var(--space-2) var(--space-3);
  border: 0;
  background: var(--brand-primary);
  color: var(--text-inverse);
}

.likes-hub__btn-primary:hover {
  background: var(--brand-primary-hover);
}

.likes-hub__btn-danger {
  width: var(--tap-min);
  padding: 0;
  border: 1px solid var(--border-default);
  background: var(--bg-surface);
  color: var(--status-danger);
}

.likes-hub__btn-danger:hover {
  background: var(--status-danger-soft);
  border-color: var(--status-danger);
}

/* ── Load More Pagination ── */
.likes-hub__more-wrap {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--space-3);
  padding-top: var(--space-1);
}

.likes-hub__more-btn {
  width: 100%;
  max-width: 240px;
  min-height: var(--cta-h);
  padding: var(--space-3) var(--space-5);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-pill);
  background: var(--bg-surface);
  color: var(--brand-primary);
  font-size: var(--text-md);
  font-weight: 600;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-2);
  user-select: none;
  transition: background-color var(--dur-fast) var(--ease-standard),
              border-color var(--dur-fast) var(--ease-standard);
}

.likes-hub__more-btn:hover:not(:disabled) {
  background: var(--brand-primary-soft);
  border-color: var(--brand-primary);
}

.likes-hub__more-btn:disabled {
  opacity: 0.7;
}

.likes-hub__spin {
  animation: likes-hub-rotate 0.85s linear infinite;
}

@keyframes likes-hub-rotate {
  to {
    transform: rotate(360deg);
  }
}

@media (prefers-reduced-motion: reduce) {
  .likes-hub__spin {
    animation: none;
  }
}
</style>
