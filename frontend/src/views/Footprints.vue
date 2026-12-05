<!-- src/views/Footprints.vue -->
<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  IconChevronLeft,
  IconLoader2,
  IconPaw,
} from '@tabler/icons-vue'
import { fetchFootprints } from '@/api'
import StateFeedback from '@/components/StateFeedback.vue'
import UnlockSheet from '@/components/UnlockSheet.vue'
import UserCardMini from '@/components/UserCardMini.vue'
import { usePagedList } from '@/composables/usePagedList'

const router = useRouter()
const initialized = ref(false)
const unlockSheetOpen = ref(false)
const unlockFeature = ref('photo')

const paged = usePagedList((pageNum) => fetchFootprints(pageNum), {
  getKey: (fp) => fp?.id,
  errorMessage: 'あしあとの読み込みに失敗しました。通信環境をご確認のうえ再試行してください。',
})

const viewFeedbackState = computed(() => {
  if (!initialized.value) return 'loading'
  return paged.feedbackState.value
})

function openUnlockSheet(feature = 'photo') {
  unlockFeature.value = feature
  unlockSheetOpen.value = true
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
  <section class="ml-page" aria-label="あしあと一覧">
    <header class="ml-header">
      <button type="button" class="ml-back-btn" aria-label="戻る" @click="goBack">
        <IconChevronLeft :size="22" :stroke-width="1.75" aria-hidden="true" />
      </button>
      <div class="ml-header__title-group">
        <h1 class="ml-header__title">あしあと</h1>
        <span
          v-if="initialized && !paged.loading.value && !paged.error.value"
          class="ml-header__count tabular-nums"
        >
          {{ paged.totalCount.value }}件
        </span>
      </div>
    </header>

    <StateFeedback
      v-if="viewFeedbackState === 'loading'"
      state="loading"
      variant="skeleton-cards"
      :skeleton-count="6"
      title="あしあとを読み込んでいます…"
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
      title="まだあしあとはありません"
      message="お相手を探してプロフィールを見てみると、あしあとがつきやすくなります。"
      action-label="お相手を探す"
      :icon="IconPaw"
      @action="router.push({ name: 'search' })"
    />

    <template v-else>
      <div class="ml-grid">
        <UserCardMini
          v-for="fp in paged.items.value"
          :key="fp.id"
          :user="fp.from_user"
          :created-at="fp.created_at"
          :link-to="`/users/${fp.from_user?.id}`"
          @unlock="openUnlockSheet($event.feature)"
        />
      </div>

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

    <UnlockSheet v-model="unlockSheetOpen" :feature="unlockFeature" />
  </section>
</template>
