<script setup>
import { computed, ref, watch } from 'vue'
import {
  IconCheck,
  IconHeart,
  IconLoader2,
  IconLock,
  IconMapPin,
  IconMessageCircle,
  IconRosetteDiscountCheckFilled,
  IconUser,
} from '@tabler/icons-vue'
import { pickUser } from '@/utils/pickAvatar'
import { shouldBlurProfilePhoto } from '@/utils/unlockStage'
import { useUser } from '@/stores/useUser'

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
    validator: (v) => ['feed', 'compact'].includes(v),
  },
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
const subtitle = computed(() => {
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

const isBlurred = computed(() => {
  if (typeof props.blurred === 'boolean') return props.blurred
  return shouldBlurProfilePhoto(props.user, props.viewerMe ?? userStore.me)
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
    :class="`user-card--${props.variant}`"
  >
    <!-- 写真エリア（4:5 大判ビジュアル、最大2バッジ、未確認時はブラー＋下端ロックピル） -->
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
          loading="lazy"
          @error="imgError = true"
        />
        <div v-else class="user-card__placeholder" aria-hidden="true">
          <IconUser :size="56" :stroke-width="1.4" />
        </div>

        <span class="user-card__lock-bar" aria-hidden="true">
          <span class="user-card__lock-pill">
            <IconLock :size="15" :stroke-width="2" />
            <span>本人確認で鮮明に表示</span>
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
          loading="lazy"
          @error="imgError = true"
        />
        <div v-else class="user-card__placeholder" aria-hidden="true">
          <IconUser :size="56" :stroke-width="1.4" />
        </div>
      </router-link>

      <!-- 写真上バッジ：最大2個（左上 LCIQ/相性ピル / 右上 本人確認済みバッジ） -->
      <span v-if="lciqBadgeText" class="user-card__lciq tabular-nums">
        <span class="user-card__lciq-dot" aria-hidden="true" />
        {{ lciqBadgeText }}
      </span>

      <span
        v-if="isVerifiedBadge"
        class="user-card__verified"
        title="本人確認済み"
        aria-label="本人確認済み"
      >
        <IconRosetteDiscountCheckFilled :size="16" aria-hidden="true" />
        <span class="user-card__verified-text">本人確認済</span>
      </span>
    </div>

    <!-- テキスト＆アクション（1行目：名前・年齢/地域、2行目：人柄が伝わる一言PR、3行目：主アクション） -->
    <div class="user-card__body">
      <router-link :to="href" class="user-card__info" @click="onCardOpen">
        <div class="user-card__row-primary">
          <h3 class="user-card__name">{{ name }}</h3>
          <span v-if="metaLine" class="user-card__meta tabular-nums">
            <IconMapPin v-if="area" :size="14" :stroke-width="1.75" class="user-card__meta-icon" aria-hidden="true" />
            <span>{{ metaLine }}</span>
          </span>
        </div>

        <p v-if="subtitle" class="user-card__tagline">
          {{ subtitle }}
        </p>
        <p v-else class="user-card__tagline is-empty">
          プロフィールを見る
        </p>
      </router-link>

      <div class="user-card__action">
        <button
          v-if="props.matched"
          type="button"
          class="user-card__btn user-card__btn--message"
          @click="emit('message', props.user.id)"
        >
          <IconMessageCircle :size="18" :stroke-width="1.75" aria-hidden="true" />
          <span>メッセージを送る</span>
        </button>

        <button
          v-else-if="props.liked"
          type="button"
          class="user-card__btn user-card__btn--liked"
          disabled
        >
          <IconCheck :size="18" :stroke-width="2" aria-hidden="true" />
          <span>いいね済み</span>
        </button>

        <button
          v-else
          type="button"
          class="user-card__btn user-card__btn--like"
          :disabled="props.liking"
          @click="emit('like', props.user.id)"
        >
          <IconLoader2 v-if="props.liking" :size="18" :stroke-width="2" class="user-card__spin" aria-hidden="true" />
          <IconHeart v-else :size="18" :stroke-width="1.75" aria-hidden="true" />
          <span>いいね！</span>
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
}

/* ── 写真（4:5 全幅大判ビジュアル） ── */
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

/* ブラー下端グラデ＋ロックピル（全面暗幕にせず上品に） */
.user-card__lock-bar {
  position: absolute;
  inset: auto 0 0 0;
  padding: var(--space-8) var(--space-4) var(--space-4);
  background: linear-gradient(to top, var(--bg-overlay) 0%, transparent 100%);
  display: flex;
  justify-content: center;
  pointer-events: none;
}

.user-card__lock-pill {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  padding: var(--space-2) var(--space-4);
  border-radius: var(--radius-pill);
  background: var(--bg-surface);
  color: var(--text-primary);
  font-size: var(--text-sm);
  font-weight: 600;
  line-height: 1.25;
  white-space: nowrap;
  box-shadow: var(--shadow-floating);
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

/* バッジ2：本人確認済みバッジ */
.user-card__verified {
  position: absolute;
  top: var(--space-3);
  right: var(--space-3);
  z-index: 1;
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  padding: var(--space-1) var(--space-2);
  border-radius: var(--radius-pill);
  background: var(--bg-surface);
  color: var(--status-success);
  font-size: var(--text-xs);
  font-weight: 600;
  line-height: 1.2;
  box-shadow: var(--shadow-card);
  pointer-events: none;
  user-select: none;
}

/* ── テキスト＆アクション ── */
.user-card__body {
  flex: 1 1 auto;
  padding: var(--space-4);
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  min-width: 0;
}

.user-card__info {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  text-decoration: none;
  color: inherit;
  min-width: 0;
}

.user-card__row-primary {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: var(--space-1) var(--space-2);
  min-width: 0;
}

.user-card__name {
  margin: 0;
  font-size: var(--text-lg);
  font-weight: 700;
  line-height: 1.35;
  color: var(--text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 100%;
}

.user-card__meta {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  font-size: var(--text-md);
  font-weight: 500;
  line-height: 1.35;
  color: var(--text-secondary);
  white-space: nowrap;
}

.user-card__meta-icon {
  color: var(--text-muted);
  flex-shrink: 0;
}

.user-card__tagline {
  margin: 0;
  font-size: var(--text-md);
  line-height: 1.55;
  color: var(--text-secondary);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  overflow-wrap: anywhere;
}

.user-card__tagline.is-empty {
  color: var(--text-muted);
  font-size: var(--text-sm);
}

.user-card__action {
  margin-top: auto;
  padding-top: var(--space-1);
}

.user-card__btn {
  width: 100%;
  min-height: var(--cta-h);
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius-pill);
  font-size: var(--text-md);
  font-weight: 600;
  line-height: 1.2;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-2);
  user-select: none;
  transition: background-color var(--dur-fast) var(--ease-standard),
              color var(--dur-fast) var(--ease-standard),
              opacity var(--dur-fast) var(--ease-standard);
}

.user-card__btn:disabled {
  cursor: default;
}

.user-card__btn--like {
  background: var(--brand-accent-strong);
  color: var(--text-inverse);
}

.user-card__btn--like:hover:not(:disabled) {
  background: var(--brand-accent-hover);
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

/* ── コンパクト自動順応（variant="compact" または MyPage 2カラム等の狭幅グリッド） ── */
.user-card--compact .user-card__body {
  padding: var(--space-3);
  gap: var(--space-2);
}

.user-card--compact .user-card__name {
  font-size: var(--text-md);
}

.user-card--compact .user-card__meta,
.user-card--compact .user-card__tagline {
  font-size: var(--text-sm);
}

.user-card--compact .user-card__tagline {
  -webkit-line-clamp: 1;
}

.user-card--compact .user-card__btn {
  min-height: var(--tap-min);
  padding: var(--space-2) var(--space-3);
  font-size: var(--text-sm);
}

.user-card--compact .user-card__verified-text {
  display: none;
}

@container (max-width: 240px) {
  .user-card__lciq {
    top: var(--space-2);
    left: var(--space-2);
    padding: var(--space-1) var(--space-2);
    font-size: var(--text-xs);
  }

  .user-card__verified {
    top: var(--space-2);
    right: var(--space-2);
    padding: var(--space-1);
  }

  .user-card__verified-text {
    display: none;
  }

  .user-card__lock-bar {
    padding: var(--space-5) var(--space-2) var(--space-2);
  }

  .user-card__lock-pill {
    padding: var(--space-1) var(--space-2);
    font-size: var(--text-xs);
  }

  .user-card__body {
    padding: var(--space-3);
    gap: var(--space-2);
  }

  .user-card__name {
    font-size: var(--text-md);
  }

  .user-card__meta,
  .user-card__tagline {
    font-size: var(--text-sm);
  }

  .user-card__tagline {
    -webkit-line-clamp: 1;
  }

  .user-card__btn {
    min-height: var(--tap-min);
    padding: var(--space-2) var(--space-3);
    font-size: var(--text-sm);
  }
}

@media (prefers-reduced-motion: reduce) {
  .user-card__spin {
    animation: none;
  }
}
</style>
