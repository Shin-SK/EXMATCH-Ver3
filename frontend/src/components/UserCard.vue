<script setup>
import { computed, ref, watch } from 'vue'
import {
  IconCheck,
  IconCrown,
  IconHeart,
  IconLoader2,
  IconLock,
  IconMessageCircle,
  IconRosetteDiscountCheckFilled,
  IconSparkles,
  IconUser,
} from '@tabler/icons-vue'
import { pickUser } from '@/utils/pickAvatar'
import { shouldBlurProfilePhoto } from '@/utils/unlockStage'
import { useUser } from '@/stores/useUser'

const VALID_TIERS = new Set(['none', 'navy', 'coral', 'gold'])

const props = defineProps({
  user: { type: Object, required: true },
  pfvs: { type: Array, default: () => [] },
  matched: { type: Boolean, default: false },
  liked: { type: Boolean, default: false },
  liking: { type: Boolean, default: false },
  linkTo: { type: String, default: '' },
  blurred: { type: Boolean, default: null },
  viewerMe: { type: Object, default: null },
  placeholders: { type: Boolean, default: false },
  variant: {
    type: String,
    default: 'feed',
    validator: (v) => ['feed', 'reco', 'compact'].includes(v),
  },
  showAction: { type: Boolean, default: null },
  eager: { type: Boolean, default: false },
})

const emit = defineEmits(['like', 'message', 'open', 'unlock'])

const userStore = useUser()
const imgError = ref(false)

const photoUrl = computed(() => pickUser(props.user))
watch(photoUrl, () => {
  imgError.value = false
})

const name = computed(() => props.user?.nickname || props.user?.username || '会員')
const age = computed(() => (props.user?.age != null && props.user?.age !== '' ? `${props.user.age}歳` : ''))
const area = computed(() => props.user?.main_area || '')
const metaLine = computed(() => [age.value, area.value].filter(Boolean).join('・'))
const bio = computed(() => (props.user?.bio || '').trim())

const firstCompatReason = computed(() => {
  const list = Array.isArray(props.user?.compat_reasons) ? props.user.compat_reasons : []
  if (!list.length) return ''
  const first = list[0]
  if (typeof first === 'string') return first.trim()
  return (first?.label || first?.detail || '').trim()
})

const subtitle = computed(() => {
  if (firstCompatReason.value) return firstCompatReason.value
  if (bio.value) return bio.value
  if (props.pfvs?.length) {
    return props.pfvs
      .map((p) => p?.value)
      .filter(Boolean)
      .slice(0, 2)
      .join(' / ')
  }
  return ''
})

const hasCompatReason = computed(() => Boolean(firstCompatReason.value))

const compatPercent = computed(() => props.user?.compat_percent ?? props.user?.compat_score ?? null)
const lciqScore = computed(() => props.user?.lciq_score ?? null)
const lciqBadgeText = computed(() => {
  if (compatPercent.value !== null && compatPercent.value !== undefined) {
    return `相性 ${compatPercent.value}%`
  }
  if (lciqScore.value !== null && lciqScore.value !== undefined) {
    return `LCIQ ${lciqScore.value}`
  }
  return ''
})

const isVerifiedBadge = computed(() => Boolean(props.user?.verification_badge))

const trustTier = computed(() => {
  const apiTier = props.user?.trust_tier
  if (VALID_TIERS.has(apiTier)) return apiTier
  if (Number(props.user?.verification_count || 0) >= 2 && props.user?.lciq_score != null) return 'gold'
  if (isVerifiedBadge.value && props.user?.lciq_score != null) return 'coral'
  if (props.user?.nickname && props.user?.main_area && props.user?.bio) return 'navy'
  return 'none'
})

const isGoldTier = computed(() => trustTier.value === 'gold')
const isCoralTier = computed(() => trustTier.value === 'coral')

const isBlurred = computed(() => {
  if (typeof props.blurred === 'boolean') return props.blurred
  return shouldBlurProfilePhoto(props.user, props.viewerMe ?? userStore.me)
})

const shouldShowAction = computed(() => {
  if (typeof props.showAction === 'boolean') return props.showAction
  return props.variant !== 'reco'
})

const href = computed(() => props.linkTo || `/users/${props.user?.id}`)

function onCardOpen() {
  emit('open', props.user?.id)
}

function onUnlockPhoto() {
  emit('unlock', { user: props.user, feature: 'photo' })
}
</script>

<template>
  <article
    class="user-card"
    :class="[
      `user-card--${props.variant}`,
      `user-card--trust-${trustTier}`,
    ]"
  >
    <!-- 写真エリア（おすすめカードと完全統一の 4:5 箱造形） -->
    <div class="user-card__media" :class="{ 'photo-blurred-wrap': isBlurred }">
      <button
        v-if="isBlurred"
        type="button"
        class="user-card__media-trigger"
        :aria-label="`${name}さんの写真を鮮明に表示する条件を見る`"
        @click="onUnlockPhoto"
      >
        <img
          v-if="photoUrl && !imgError"
          :src="photoUrl"
          :alt="`${name}さんのプロフィール写真`"
          class="user-card__img photo-blurred-img"
          :loading="props.eager ? 'eager' : 'lazy'"
          :fetchpriority="props.eager ? 'high' : undefined"
          decoding="async"
          @error="imgError = true"
        />
        <div v-else class="user-card__placeholder" aria-hidden="true">
          <IconUser :size="48" :stroke-width="1.4" />
        </div>

        <span class="user-card__lock-bar" aria-hidden="true">
          <span class="user-card__lock-pill">
            <IconLock :size="14" :stroke-width="2" />
            <span>本人確認で鮮明に</span>
          </span>
        </span>
      </button>

      <router-link
        v-else
        :to="href"
        class="user-card__media-link"
        :aria-label="`${name}さんのプロフィールを見る`"
        @click="onCardOpen"
      >
        <img
          v-if="photoUrl && !imgError"
          :src="photoUrl"
          :alt="`${name}さんのプロフィール写真`"
          class="user-card__img"
          :loading="props.eager ? 'eager' : 'lazy'"
          :fetchpriority="props.eager ? 'high' : undefined"
          decoding="async"
          @error="imgError = true"
        />
        <div v-else class="user-card__placeholder" aria-hidden="true">
          <IconUser :size="48" :stroke-width="1.4" />
        </div>
      </router-link>

      <!-- 写真上バッジ：最大2個（左上 LCIQ/相性ピル / 右上 本人確認サークルアイコン） -->
      <span v-if="lciqBadgeText" class="user-card__lciq tabular-nums">
        <span class="user-card__lciq-dot" aria-hidden="true" />
        {{ lciqBadgeText }}
      </span>

      <span
        v-if="isGoldTier"
        class="user-card__gold-pill"
        title="フル確認済"
        aria-label="フル確認済"
      >
        <IconCrown :size="14" :stroke-width="2.1" aria-hidden="true" />
        <span class="user-card__gold-pill-text">フル確認済</span>
      </span>

      <span
        v-else-if="isVerifiedBadge"
        class="user-card__verified"
        :class="{ 'is-coral': isCoralTier }"
        :title="props.user?.trust_label || '本人確認済み'"
        :aria-label="props.user?.trust_label || '本人確認済み'"
      >
        <IconRosetteDiscountCheckFilled :size="16" aria-hidden="true" />
      </span>
    </div>

    <!-- 下部ボックス（おすすめカードと同一の静かな余白＆タイポグラフィ＋上品なインラインアクション） -->
    <div class="user-card__footer" :class="{ 'has-action': shouldShowAction }">
      <router-link :to="href" class="user-card__info" @click="onCardOpen">
        <div class="user-card__heading">
          <span class="user-card__name">{{ name }}</span>
          <span v-if="metaLine" class="user-card__meta tabular-nums">{{ metaLine }}</span>
        </div>

        <p class="user-card__tagline" :class="{ 'is-empty': !subtitle }">
          <IconSparkles
            v-if="hasCompatReason"
            :size="14"
            :stroke-width="1.75"
            class="user-card__reason-icon"
            aria-hidden="true"
          />
          <span>{{ subtitle || 'プロフィールを見る' }}</span>
        </p>
      </router-link>

      <div v-if="shouldShowAction" class="user-card__action">
        <button
          v-if="props.matched"
          type="button"
          class="user-card__btn user-card__btn--message"
          aria-label="メッセージを送る"
          @click="emit('message', props.user.id)"
        >
          <IconMessageCircle :size="16" :stroke-width="1.75" aria-hidden="true" />
          <span>トーク</span>
        </button>

        <button
          v-else-if="props.liked"
          type="button"
          class="user-card__btn user-card__btn--liked"
          aria-label="いいね済み"
          disabled
        >
          <IconCheck :size="16" :stroke-width="2" aria-hidden="true" />
          <span>済み</span>
        </button>

        <button
          v-else
          type="button"
          class="user-card__btn user-card__btn--like"
          :disabled="props.liking"
          aria-label="いいねを送る"
          @click="emit('like', props.user.id)"
        >
          <IconLoader2 v-if="props.liking" :size="16" :stroke-width="2" class="user-card__spin" aria-hidden="true" />
          <IconHeart v-else :size="16" :stroke-width="1.75" aria-hidden="true" />
          <span>いいね</span>
        </button>
      </div>
    </div>
  </article>
</template>

<style scoped>
.user-card {
  container-type: inline-size;
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-card);
  overflow: hidden;
  display: flex;
  flex-direction: column;
  min-width: 0;
  transition: box-shadow var(--dur-fast) var(--ease-standard);
}

.user-card__media-link:active .user-card__img {
  transform: scale(0.988);
}

.user-card__info:active {
  opacity: 0.78;
}

@media (hover: hover) {
  .user-card:hover {
    box-shadow: var(--shadow-floating);
  }
}

/* ── 写真エリア（4:5 統一造形） ── */
.user-card__media {
  position: relative;
  width: 100%;
  aspect-ratio: 4 / 5;
  background: var(--bg-subtle);
  overflow: hidden;
}

.user-card__media-link,
.user-card__media-trigger {
  position: relative;
  display: block;
  width: 100%;
  height: 100%;
  padding: 0;
  border: 0;
  background: transparent;
  overflow: hidden;
}

.user-card__img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center top;
  display: block;
  transition: transform var(--dur-fast) var(--ease-standard);
}

.user-card__placeholder {
  width: 100%;
  height: 100%;
  background: var(--bg-tint);
  color: var(--text-muted);
  display: flex;
  align-items: center;
  justify-content: center;
}

/* ブラー下端グラデ＋ロックピル */
.user-card__lock-bar {
  position: absolute;
  inset: auto 0 0 0;
  padding: var(--space-6) var(--space-3) var(--space-3);
  background: linear-gradient(to top, var(--bg-overlay) 0%, transparent 100%);
  display: flex;
  justify-content: center;
  pointer-events: none;
}

.user-card__lock-pill {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  padding: var(--space-1) var(--space-3);
  border-radius: var(--radius-pill);
  background: var(--bg-surface);
  color: var(--text-primary);
  font-size: var(--text-xs);
  font-weight: 600;
  line-height: 1.25;
  white-space: nowrap;
  box-shadow: var(--shadow-card);
}

/* バッジ1：LCIQ / 相性ピル */
.user-card__lciq {
  position: absolute;
  top: var(--space-3);
  left: var(--space-3);
  z-index: 1;
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  padding: var(--space-1) var(--space-3);
  border-radius: var(--radius-pill);
  background: var(--lciq-soft);
  border: 1px solid var(--lciq-border);
  color: var(--lciq-text);
  font-size: var(--text-sm);
  font-weight: 600;
  line-height: 1.25;
  box-shadow: var(--shadow-card);
  pointer-events: none;
  user-select: none;
}

.user-card__lciq-dot {
  width: 6px;
  height: 6px;
  border-radius: var(--radius-pill);
  background: var(--lciq-main);
  flex-shrink: 0;
}

.user-card--trust-gold {
  border-color: var(--trust-gold-border);
}

.user-card__gold-pill {
  position: absolute;
  top: var(--space-3);
  right: var(--space-3);
  z-index: 2;
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  padding: var(--space-1) var(--space-2);
  border-radius: var(--radius-pill);
  background: var(--trust-gold-soft);
  border: 1px solid var(--trust-gold-border);
  color: var(--trust-gold-text);
  font-size: var(--text-xs);
  font-weight: 700;
  line-height: 1.2;
  box-shadow: var(--shadow-card);
  pointer-events: none;
  user-select: none;
}

/* バッジ2：本人確認サークルアイコン（28×28px 静かな造形） */
.user-card__verified {
  position: absolute;
  top: var(--space-3);
  right: var(--space-3);
  z-index: 1;
  width: 28px;
  height: 28px;
  border-radius: var(--radius-pill);
  background: var(--bg-surface);
  color: var(--status-success);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  box-shadow: var(--shadow-card);
  pointer-events: none;
  user-select: none;
}

.user-card__verified.is-coral {
  box-shadow: 0 0 0 1.5px var(--trust-coral-ring), var(--shadow-card);
}

/* ── 下部ボックス（おすすめカードと同一プロポーション） ── */
.user-card__footer {
  flex: 1 1 auto;
  padding: var(--space-3) var(--space-4) var(--space-4);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  min-width: 0;
}

.user-card__info {
  flex: 1 1 auto;
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  text-decoration: none;
  color: inherit;
  min-width: 0;
}

.user-card__heading {
  display: flex;
  align-items: baseline;
  gap: var(--space-2);
  min-width: 0;
}

.user-card__name {
  font-size: var(--text-base);
  font-weight: 700;
  line-height: 1.35;
  color: var(--text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex: 0 1 auto;
  min-width: 0;
}

.user-card__meta {
  font-size: var(--text-sm);
  font-weight: 500;
  line-height: 1.35;
  color: var(--text-secondary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  flex: 1 1 auto;
  min-width: 0;
}

.user-card__tagline {
  margin: 0;
  display: flex;
  align-items: center;
  gap: var(--space-1);
  font-size: var(--text-sm);
  line-height: 1.45;
  color: var(--text-secondary);
  min-width: 0;
}

.user-card__tagline span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.user-card--feed .user-card__tagline {
  align-items: flex-start;
}

.user-card--feed .user-card__tagline span {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  white-space: normal;
  overflow: hidden;
}

.user-card--feed .user-card__reason-icon {
  margin-top: 3px;
}

.user-card__tagline.is-empty {
  color: var(--text-muted);
}

.user-card__reason-icon {
  color: var(--lciq-text);
  flex-shrink: 0;
}

.user-card__action {
  flex-shrink: 0;
}

.user-card__btn {
  min-height: var(--tap-min);
  padding: 0 var(--space-4);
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
              color var(--dur-fast) var(--ease-standard),
              transform var(--dur-fast) var(--ease-standard),
              opacity var(--dur-fast) var(--ease-standard);
}

.user-card__btn:active:not(:disabled) {
  transform: scale(0.96);
}

.user-card__btn:disabled {
  cursor: default;
}

.user-card__btn--like {
  background: var(--brand-accent-soft);
  color: var(--brand-accent-text);
}

.user-card__btn--like:hover:not(:disabled) {
  background: var(--brand-accent-strong);
  color: var(--text-inverse);
}

.user-card__btn--liked {
  background: var(--bg-subtle);
  color: var(--text-muted);
}

.user-card__btn--message {
  background: var(--brand-primary);
  color: var(--text-inverse);
}

.user-card__btn--message:hover {
  background: var(--brand-primary-hover);
}

.user-card__spin {
  animation: user-card-rotate 0.8s linear infinite;
}

@keyframes user-card-rotate {
  to {
    transform: rotate(360deg);
  }
}

/* ── 狭幅コンテナ自動順応（MyPage 2カラム等 & variant="compact"） ── */
.user-card--compact .user-card__footer {
  flex-direction: column;
  align-items: stretch;
  padding: var(--space-3);
  gap: var(--space-2);
}

.user-card--compact .user-card__action,
.user-card--compact .user-card__btn {
  width: 100%;
}

.user-card--compact .user-card__name {
  font-size: var(--text-md);
}

@container (max-width: 260px) {
  .user-card__lciq {
    top: var(--space-2);
    left: var(--space-2);
    padding: var(--space-1) var(--space-2);
    font-size: var(--text-xs);
  }

  .user-card__verified {
    top: var(--space-2);
    right: var(--space-2);
    width: 24px;
    height: 24px;
  }

  .user-card__gold-pill {
    top: var(--space-2);
    right: var(--space-2);
    padding: var(--space-1);
  }

  .user-card__gold-pill-text {
    display: none;
  }

  .user-card__lock-bar {
    padding: var(--space-5) var(--space-2) var(--space-2);
  }

  .user-card__lock-pill {
    padding: var(--space-1) var(--space-2);
  }

  .user-card__footer.has-action {
    flex-direction: column;
    align-items: stretch;
    padding: var(--space-3);
    gap: var(--space-2);
  }

  .user-card__action,
  .user-card__btn {
    width: 100%;
  }

  .user-card__name {
    font-size: var(--text-md);
  }
}

@media (prefers-reduced-motion: reduce) {
  .user-card,
  .user-card__img,
  .user-card__btn {
    transition: none;
  }

  .user-card__media-link:active .user-card__img,
  .user-card__btn:active:not(:disabled) {
    transform: none;
  }

  .user-card__spin {
    animation: none;
  }
}
</style>
