<!-- src/components/UserCardMini.vue -->
<script setup>
import { computed, ref, watch } from 'vue'
import {
  IconClock,
  IconCrown,
  IconLock,
  IconRosetteDiscountCheckFilled,
  IconUser,
} from '@tabler/icons-vue'
import { pickUser } from '@/utils/pickAvatar'
import { shouldBlurProfilePhoto } from '@/utils/unlockStage'
import { useUser } from '@/stores/useUser'

const VALID_TIERS = new Set(['none', 'navy', 'coral', 'gold'])

const props = defineProps({
  user: { type: Object, required: true },
  createdAt: { type: String, default: '' },
  size: { type: Number, default: 76 },
  width: { type: [Number, String], default: null },
  linkTo: { type: String, default: '' },
  blurred: { type: Boolean, default: null },
  viewerMe: { type: Object, default: null },
  compatPercent: { type: [Number, String], default: null },
  compatReasons: { type: Array, default: () => [] },
})

const emit = defineEmits(['open', 'unlock'])

const userStore = useUser()
const imgError = ref(false)

const photoUrl = computed(() => pickUser(props.user))
watch(photoUrl, () => {
  imgError.value = false
})

const name = computed(() => props.user?.nickname || props.user?.username || '会員')
const ageText = computed(() => (props.user?.age != null && props.user?.age !== '' ? `${props.user.age}歳` : ''))
const areaText = computed(() => props.user?.main_area || '')
const metaLine = computed(() => [ageText.value, areaText.value].filter(Boolean).join('・'))

const formattedTime = computed(() => {
  if (!props.createdAt) return ''
  const raw = String(props.createdAt)
  const match = raw.match(/^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})/)
  if (match) {
    return `${match[2]}/${match[3]} ${match[4]}:${match[5]}`
  }
  return raw.slice(0, 16).replace('T', ' ')
})

const href = computed(() => props.linkTo || `/users/${props.user?.id}`)

const resolvedCompat = computed(
  () => props.compatPercent ?? props.user?.compat_percent ?? props.user?.compat_score ?? null,
)
const lciqScore = computed(() => props.user?.lciq_score ?? null)
const lciqBadgeText = computed(() => {
  if (resolvedCompat.value !== null && resolvedCompat.value !== undefined && resolvedCompat.value !== '') {
    return `相性 ${resolvedCompat.value}%`
  }
  if (lciqScore.value !== null && lciqScore.value !== undefined && lciqScore.value !== '') {
    return `LCIQ ${lciqScore.value}`
  }
  return ''
})

const reasonLine = computed(() => {
  const list = props.compatReasons?.length ? props.compatReasons : props.user?.compat_reasons || []
  if (!Array.isArray(list) || !list.length) return ''
  return list
    .slice(0, 2)
    .map((r) => (typeof r === 'string' ? r : r?.label || ''))
    .filter(Boolean)
    .join('・')
})

const trustTier = computed(() => {
  const apiTier = props.user?.trust_tier
  if (VALID_TIERS.has(apiTier)) return apiTier
  if (Number(props.user?.verification_count || 0) >= 2 && props.user?.lciq_score != null) return 'gold'
  if (Boolean(props.user?.verification_badge) && props.user?.lciq_score != null) return 'coral'
  if (props.user?.nickname && props.user?.main_area && props.user?.bio) return 'navy'
  return 'none'
})

const isGoldTier = computed(() => trustTier.value === 'gold')
const isVerifiedBadge = computed(() => Boolean(props.user?.verification_badge))

const isBlurred = computed(() => {
  if (typeof props.blurred === 'boolean') return props.blurred
  return shouldBlurProfilePhoto(props.user, props.viewerMe ?? userStore.me)
})

const cardVars = computed(() => {
  const vars = {}
  if (props.size) {
    vars['--ucm-avatar-size'] = `${Number(props.size)}px`
  }
  if (props.width != null && props.width !== '') {
    vars['--ucm-card-width'] = typeof props.width === 'number' ? `${props.width}px` : props.width
  }
  return vars
})

function onOpen() {
  emit('open', props.user?.id)
}

function onUnlockPhoto() {
  emit('unlock', { user: props.user, feature: 'photo' })
}
</script>

<template>
  <article
    class="ucm-card"
    :class="{
      'has-fixed-width': props.width != null && props.width !== '',
      'is-gold': isGoldTier,
    }"
    :style="cardVars"
  >
    <!-- 円形アバター＋信頼リング（未本人確認時はブラー＋ロック表示） -->
    <div class="ucm-media">
      <button
        v-if="isBlurred"
        type="button"
        class="ucm-avatar-trigger"
        :aria-label="`${name}さんの写真を鮮明に表示する条件を見る`"
        @click="onUnlockPhoto"
      >
        <span class="ucm-ring" :class="`ucm-ring--${trustTier}`">
          <span class="ucm-avatar-frame photo-blurred-wrap">
            <img
              v-if="photoUrl && !imgError"
              :src="photoUrl"
              :alt="`${name}さんのプロフィール写真`"
              class="ucm-avatar-img photo-blurred-img"
              loading="lazy"
              @error="imgError = true"
            />
            <span v-else class="ucm-avatar-placeholder" aria-hidden="true">
              <IconUser :size="30" :stroke-width="1.5" />
            </span>
          </span>
        </span>
        <span class="ucm-lock-badge" aria-hidden="true">
          <IconLock :size="12" :stroke-width="2" />
        </span>
      </button>

      <router-link
        v-else
        :to="href"
        class="ucm-avatar-link"
        :aria-label="`${name}さんのプロフィールを見る`"
        @click="onOpen"
      >
        <span class="ucm-ring" :class="`ucm-ring--${trustTier}`">
          <span class="ucm-avatar-frame">
            <img
              v-if="photoUrl && !imgError"
              :src="photoUrl"
              :alt="`${name}さんのプロフィール写真`"
              class="ucm-avatar-img"
              loading="lazy"
              @error="imgError = true"
            />
            <span v-else class="ucm-avatar-placeholder" aria-hidden="true">
              <IconUser :size="30" :stroke-width="1.5" />
            </span>
          </span>
        </span>
        <span
          v-if="isGoldTier"
          class="ucm-gold-badge"
          title="独身証明・フル確認済"
          aria-label="独身証明・フル確認済"
        >
          <IconCrown :size="13" :stroke-width="2.1" aria-hidden="true" />
        </span>
        <span
          v-else-if="isVerifiedBadge"
          class="ucm-verified-badge"
          title="本人確認済み"
          aria-label="本人確認済み"
        >
          <IconRosetteDiscountCheckFilled :size="16" aria-hidden="true" />
        </span>
      </router-link>
    </div>

    <!-- 情報エリア -->
    <router-link :to="href" class="ucm-body" @click="onOpen">
      <div class="ucm-name">{{ name }}</div>
      <div v-if="metaLine" class="ucm-meta tabular-nums">{{ metaLine }}</div>

      <span v-if="lciqBadgeText" class="ucm-lciq tabular-nums">
        <span class="ucm-lciq-dot" aria-hidden="true" />
        <span>{{ lciqBadgeText }}</span>
      </span>

      <p v-if="reasonLine" class="ucm-reason">{{ reasonLine }}</p>

      <div v-if="formattedTime" class="ucm-time tabular-nums">
        <IconClock :size="13" :stroke-width="1.75" aria-hidden="true" />
        <span>{{ formattedTime }}</span>
      </div>
    </router-link>
  </article>
</template>

<style scoped>
.ucm-card {
  width: 100%;
  min-width: 0;
  padding: var(--space-4) var(--space-3) var(--space-3);
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-card);
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: var(--space-2);
  transition: border-color var(--dur-fast) var(--ease-standard);
}

.ucm-card.is-gold {
  border-color: var(--trust-gold-border);
}

.ucm-card.has-fixed-width {
  width: var(--ucm-card-width);
  flex-shrink: 0;
}

.ucm-card:hover {
  border-color: var(--border-default);
}

.ucm-card.is-gold:hover {
  border-color: var(--trust-gold-solid);
}

.ucm-media {
  position: relative;
  display: flex;
  justify-content: center;
}

.ucm-avatar-link,
.ucm-avatar-trigger {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: var(--tap-min);
  min-height: var(--tap-min);
  padding: 0;
  border: 0;
  background: transparent;
  text-decoration: none;
  user-select: none;
}

.ucm-ring {
  width: var(--ucm-avatar-size, 76px);
  height: var(--ucm-avatar-size, 76px);
  border-radius: var(--radius-pill);
  padding: 2px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-sizing: border-box;
}

.ucm-ring--none {
  padding: 1px;
  background: var(--trust-none-ring);
}

.ucm-ring--navy {
  padding: 2px;
  background: var(--trust-navy-ring);
}

.ucm-ring--coral {
  padding: 2px;
  background: var(--trust-coral-ring);
}

.ucm-ring--gold {
  padding: 3px;
  background: var(--trust-gold-ring);
  box-shadow: var(--trust-gold-glow);
}

.ucm-avatar-frame {
  width: 100%;
  height: 100%;
  border-radius: var(--radius-pill);
  overflow: hidden;
  background: var(--bg-tint);
  box-shadow: 0 0 0 2px var(--bg-surface);
  display: flex;
  align-items: center;
  justify-content: center;
}

.ucm-avatar-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center top;
  display: block;
}

.ucm-avatar-placeholder {
  width: 100%;
  height: 100%;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: var(--text-muted);
}

.ucm-verified-badge,
.ucm-gold-badge,
.ucm-lock-badge {
  position: absolute;
  right: 0;
  bottom: 0;
  width: 24px;
  height: 24px;
  border-radius: var(--radius-pill);
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  box-shadow: var(--shadow-card);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  pointer-events: none;
}

.ucm-verified-badge {
  color: var(--status-success);
}

.ucm-gold-badge {
  background: var(--trust-gold-soft);
  border-color: var(--trust-gold-border);
  color: var(--trust-gold-text);
}

.ucm-lock-badge {
  color: var(--brand-primary);
}

.ucm-body {
  width: 100%;
  min-width: 0;
  min-height: var(--tap-min);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--space-1);
  color: inherit;
  text-decoration: none;
}

.ucm-name {
  max-width: 100%;
  font-size: var(--text-md);
  font-weight: 700;
  line-height: 1.35;
  color: var(--text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.ucm-meta {
  max-width: 100%;
  font-size: var(--text-sm);
  line-height: 1.35;
  color: var(--text-secondary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.ucm-lciq {
  margin-top: var(--space-1);
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  padding: 2px var(--space-2);
  border-radius: var(--radius-pill);
  background: var(--lciq-soft);
  border: 1px solid var(--lciq-border);
  color: var(--lciq-text);
  font-size: var(--text-xs);
  font-weight: 600;
  line-height: 1.3;
  white-space: nowrap;
  user-select: none;
}

.ucm-lciq-dot {
  width: 6px;
  height: 6px;
  border-radius: var(--radius-pill);
  background: var(--lciq-main);
  flex-shrink: 0;
}

.ucm-reason {
  margin: var(--space-1) 0 0;
  max-width: 100%;
  font-size: var(--text-xs);
  line-height: 1.4;
  color: var(--text-secondary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.ucm-time {
  margin-top: var(--space-1);
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  font-size: var(--text-xs);
  line-height: 1.2;
  color: var(--text-muted);
}
</style>
