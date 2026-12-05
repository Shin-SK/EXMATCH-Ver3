<!-- src/views/Matches.vue -->
<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  IconChevronLeft,
  IconHeartHandshake,
  IconLoader2,
  IconLock,
  IconMessageCircle,
  IconUser,
  IconUserOff,
} from '@tabler/icons-vue'
import { fetchMatches, unmatchUser } from '@/api'
import ConfirmSheet from '@/components/ConfirmSheet.vue'
import StateFeedback from '@/components/StateFeedback.vue'
import UnlockSheet from '@/components/UnlockSheet.vue'
import { usePagedList } from '@/composables/usePagedList'
import { useUnread } from '@/stores/useUnread'
import { useUser } from '@/stores/useUser'
import { pickUser } from '@/utils/pickAvatar'
import { shouldBlurProfilePhoto } from '@/utils/unlockStage'

const router = useRouter()
const unread = useUnread()
const userStore = useUser()

const initialized = ref(false)
const failedImgIds = ref(new Set())

const partner = (m) => m?.partner || m?.user || {}

const paged = usePagedList((pageNum) => fetchMatches(pageNum), {
  getKey: (m) => m?.id,
  errorMessage: 'マッチ一覧の読み込みに失敗しました。通信環境をご確認のうえ再試行してください。',
})

const viewFeedbackState = computed(() => {
  if (!initialized.value) return 'loading'
  return paged.feedbackState.value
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

function formatDateTime(iso) {
  if (!iso) return ''
  const match = String(iso).match(/^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})/)
  if (match) return `${match[1]}/${match[2]}/${match[3]} ${match[4]}:${match[5]}`
  return String(iso).slice(0, 16).replace('T', ' ')
}

function partnerName(m) {
  const u = partner(m)
  return u.nickname || u.username || '会員'
}

function partnerPhoto(m) {
  const u = partner(m)
  if (!u.id || failedImgIds.value.has(u.id)) return ''
  return pickUser(u)
}

function markImgFailed(uid) {
  if (!uid) return
  failedImgIds.value = new Set([...failedImgIds.value, uid])
}

function isPartnerBlurred(m) {
  return shouldBlurProfilePhoto(partner(m), userStore.me)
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
    paged.removeItem((r) => partner(r).id === uid)
    confirmOpen.value = false
    confirmTarget.value = null
  } catch (e) {
    confirmOpen.value = false
    noticeSheet.title = 'マッチを解除できませんでした'
    noticeSheet.message = '通信環境をご確認のうえ、もう一度お試しください。'
    noticeSheet.tone = 'danger'
    noticeSheet.open = true
    console.error('[Unmatch]', e?.response?.status, e?.response?.data || e)
  } finally {
    unmatching.value = false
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
    await Promise.all([
      unread.refresh().catch(() => {}),
      paged.refresh(),
    ])
  } finally {
    initialized.value = true
  }
})
</script>

<template>
  <section class="ml-page" aria-label="マッチ一覧">
    <header class="ml-header">
      <button type="button" class="ml-back-btn" aria-label="戻る" @click="goBack">
        <IconChevronLeft :size="22" :stroke-width="1.75" aria-hidden="true" />
      </button>
      <div class="ml-header__title-group">
        <h1 class="ml-header__title">マッチ</h1>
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
      :skeleton-count="5"
      title="マッチ一覧を読み込んでいます…"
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
      title="まだマッチしたお相手はいません"
      message="気になるお相手にいいねを送って、出会いを見つけましょう。"
      action-label="お相手を探す"
      :icon="IconHeartHandshake"
      @action="router.push({ name: 'search' })"
    />

    <template v-else>
      <ul class="ml-list">
        <li v-for="m in paged.items.value" :key="m.id" class="ml-row">
          <!-- アバター（未本人確認時はブラー＋アンロック起動） -->
          <button
            v-if="isPartnerBlurred(m)"
            type="button"
            class="ml-avatar-trigger"
            :aria-label="`${partnerName(m)}さんの写真を鮮明に表示する条件を見る`"
            @click="openUnlockSheet('photo')"
          >
            <span class="ml-avatar-frame photo-blurred-wrap">
              <img
                v-if="partnerPhoto(m)"
                :src="partnerPhoto(m)"
                :alt="`${partnerName(m)}さんのプロフィール写真`"
                class="ml-avatar-img photo-blurred-img"
                loading="lazy"
                @error="markImgFailed(partner(m).id)"
              />
              <span v-else class="ml-avatar-placeholder" aria-hidden="true">
                <IconUser :size="24" :stroke-width="1.5" />
              </span>
            </span>
            <span class="ml-avatar-lock" aria-hidden="true">
              <IconLock :size="12" :stroke-width="2" />
            </span>
          </button>

          <router-link
            v-else
            :to="`/users/${partner(m).id}`"
            class="ml-avatar-link"
            :aria-label="`${partnerName(m)}さんのプロフィールを見る`"
          >
            <span class="ml-avatar-frame">
              <img
                v-if="partnerPhoto(m)"
                :src="partnerPhoto(m)"
                :alt="`${partnerName(m)}さんのプロフィール写真`"
                class="ml-avatar-img"
                loading="lazy"
                @error="markImgFailed(partner(m).id)"
              />
              <span v-else class="ml-avatar-placeholder" aria-hidden="true">
                <IconUser :size="24" :stroke-width="1.5" />
              </span>
            </span>
          </router-link>

          <!-- お相手情報 -->
          <router-link :to="`/users/${partner(m).id}`" class="ml-row-main">
            <span class="ml-row-name-line">
              <span class="ml-row-name">{{ partnerName(m) }}</span>
              <span v-if="unread.of(partner(m).id)" class="ml-unread-pill tabular-nums">
                {{ unread.of(partner(m).id) > 99 ? '99+' : unread.of(partner(m).id) }}
              </span>
            </span>
            <span class="ml-row-meta tabular-nums">
              マッチ成立 {{ formatDateTime(m.created_at) }}
            </span>
          </router-link>

          <!-- アクション（44px+タップ領域） -->
          <div class="ml-row-actions">
            <button
              type="button"
              class="ml-btn-primary"
              :aria-label="`${partnerName(m)}さんとメッセージする`"
              @click="toChat(partner(m).id)"
            >
              <IconMessageCircle :size="16" :stroke-width="1.75" aria-hidden="true" />
              <span>トーク</span>
            </button>
            <button
              type="button"
              class="ml-btn-danger-ghost"
              :aria-label="`${partnerName(m)}さんとのマッチを解除する`"
              @click="requestUnmatch(m)"
            >
              <IconUserOff :size="16" :stroke-width="1.75" aria-hidden="true" />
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
