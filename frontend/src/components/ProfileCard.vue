<script setup>
import { computed, ref, watch } from 'vue'
import {
  IconCrown,
  IconLock,
  IconMapPin,
  IconPencil,
  IconRosetteDiscountCheckFilled,
  IconUser,
} from '@tabler/icons-vue'
import { useUser } from '@/stores/useUser'
import { shouldBlurProfilePhoto } from '@/utils/unlockStage'

const VALID_TIERS = new Set(['none', 'navy', 'coral', 'gold'])

const props = defineProps({
  user: { type: Object, required: true },
  editable: { type: Boolean, default: false },
  editTo: { type: [String, Object], default: () => ({ name: 'profile-edit' }) },
  showPairs: { type: Boolean, default: true },
  blurred: { type: Boolean, default: null },
  viewerMe: { type: Object, default: null },
})

const emit = defineEmits(['unlock'])

const userStore = useUser()

const name = computed(() => props.user?.nickname || props.user?.username || '会員')
const age = computed(() => (props.user?.age != null && props.user?.age !== '' ? `${props.user.age}歳` : ''))
const area = computed(() => props.user?.main_area || '')
const metaLine = computed(() => [age.value, area.value].filter(Boolean).join('・'))
const bio = computed(() => (props.user?.bio || '').trim())
const isVerifiedBadge = computed(() => Boolean(props.user?.verification_badge))

const trustTier = computed(() => {
  const apiTier = props.user?.trust_tier
  if (VALID_TIERS.has(apiTier)) return apiTier
  if (Number(props.user?.verification_count || 0) >= 2 && props.user?.lciq_score != null) return 'gold'
  if (isVerifiedBadge.value && props.user?.lciq_score != null) return 'coral'
  if (props.user?.nickname && props.user?.main_area && props.user?.bio) return 'navy'
  return 'none'
})

const trustBadgeLabel = computed(() => {
  if (trustTier.value === 'gold') return 'フル確認済'
  if (props.user?.trust_label) return props.user.trust_label
  if (trustTier.value === 'coral') return 'LCIQ・本人確認済'
  if (isVerifiedBadge.value) return '本人確認済み'
  return ''
})

const pairs = computed(() => {
  const u = props.user
  if (!u) return []
  const bt = u.blood_type || ''
  const gender = ({ male: '男性', female: '女性' })[u.gender] || ''
  const ageVal = u.age != null && u.age !== '' ? `${u.age}歳` : ''
  return [
    ['年齢', ageVal],
    ['血液型', bt],
    ['性別', gender],
  ].filter(([, value]) => Boolean(value))
})

const photos = computed(() => {
  const ps = Array.isArray(props.user?.photos)
    ? props.user.photos.filter((p) => p?.image_url)
    : []
  if (ps.length) return ps
  const fallbackUrl = props.user?.profile_image_url || ''
  return [{ id: 'fallback', image_url: fallbackUrl }]
})

const current = ref(0)
watch(photos, () => {
  current.value = 0
})

const mainPhoto = computed(() => photos.value[current.value] || photos.value[0])
const photoFailed = ref(false)
watch(mainPhoto, () => {
  photoFailed.value = false
})

const hasPhoto = computed(() => Boolean(mainPhoto.value?.image_url) && !photoFailed.value)

const isBlurred = computed(() => {
  if (typeof props.blurred === 'boolean') return props.blurred
  return shouldBlurProfilePhoto(props.user, props.viewerMe ?? userStore.me)
})

function onUnlockClick() {
  emit('unlock', { user: props.user, feature: 'photo' })
}

const canNavigatePhotos = computed(() => photos.value.length > 1 && !isBlurred.value)

function prevPhoto() {
  if (!canNavigatePhotos.value) return
  current.value = (current.value - 1 + photos.value.length) % photos.value.length
}

function nextPhoto() {
  if (!canNavigatePhotos.value) return
  current.value = (current.value + 1) % photos.value.length
}

let swipeStartX = 0
let swipeStartY = 0
let swipeActive = false

function onStageTouchStart(e) {
  if (!canNavigatePhotos.value) return
  const t = e.touches?.[0]
  if (!t) return
  swipeStartX = t.clientX
  swipeStartY = t.clientY
  swipeActive = true
}

function onStageTouchEnd(e) {
  if (!swipeActive) return
  swipeActive = false
  const t = e.changedTouches?.[0]
  if (!t) return
  const dx = t.clientX - swipeStartX
  const dy = t.clientY - swipeStartY
  if (Math.abs(dx) >= 40 && Math.abs(dx) > Math.abs(dy) * 1.2) {
    if (dx < 0) nextPhoto()
    else prevPhoto()
  }
}
</script>

<template>
  <div class="profile-card">
    <div class="profile-card__gallery">
      <div
        class="profile-card__stage"
        :class="{
          'is-empty': !hasPhoto,
          'is-gold': trustTier === 'gold',
          'has-multi': photos.length > 1,
          'photo-blurred-wrap': isBlurred && hasPhoto,
        }"
        @touchstart.passive="onStageTouchStart"
        @touchend.passive="onStageTouchEnd"
      >
        <!-- 上部インジケータバー（複数枚時） -->
        <div
          v-if="photos.length > 1"
          class="profile-card__progress"
          aria-hidden="true"
        >
          <span
            v-for="(p, i) in photos"
            :key="p.id ?? i"
            class="profile-card__progress-seg"
            :class="{ 'is-active': i === current }"
          />
        </div>

        <img
          v-if="hasPhoto"
          :src="mainPhoto.image_url"
          :alt="`${name}さんのプロフィール写真`"
          class="profile-card__img"
          :class="{ 'photo-blurred-img': isBlurred }"
          @error="photoFailed = true"
        />
        <div v-else class="profile-card__placeholder" aria-hidden="true">
          <IconUser :size="56" :stroke-width="1.5" />
        </div>

        <!-- 左右タップ切替ゾーン（複数枚・鮮明表示時） -->
        <div v-if="canNavigatePhotos" class="profile-card__tap-zones">
          <button
            type="button"
            class="profile-card__tap-zone"
            aria-label="前の写真を見る"
            @click="prevPhoto"
          />
          <button
            type="button"
            class="profile-card__tap-zone"
            aria-label="次の写真を見る"
            @click="nextPhoto"
          />
        </div>

        <!-- 控えめな下部暗グラデーション（写真あり時のみ） -->
        <div v-if="hasPhoto" class="profile-card__scrim" aria-hidden="true" />

        <!-- 左上：複数枚カウンター -->
        <span v-if="photos.length > 1" class="profile-card__counter tabular-nums">
          {{ current + 1 }} / {{ photos.length }}
        </span>

        <!-- 右上：編集ボタン（マイページ等）または本人確認バッジ -->
        <router-link
          v-if="props.editable"
          :to="props.editTo"
          class="profile-card__edit-btn"
          aria-label="プロフィール画像を編集"
        >
          <IconPencil :size="18" :stroke-width="1.75" aria-hidden="true" />
        </router-link>

        <span
          v-else-if="trustTier === 'gold'"
          class="profile-card__trust-pill profile-card__trust-pill--gold"
          :aria-label="trustBadgeLabel"
        >
          <IconCrown :size="15" :stroke-width="2.1" aria-hidden="true" />
          <span>{{ trustBadgeLabel }}</span>
        </span>

        <span
          v-else-if="trustBadgeLabel"
          class="profile-card__verified"
          :class="{ 'is-coral': trustTier === 'coral' }"
          :aria-label="trustBadgeLabel"
        >
          <IconRosetteDiscountCheckFilled :size="16" aria-hidden="true" />
          <span>{{ trustBadgeLabel }}</span>
        </span>

        <!-- ブラー時：タップでアンロックシートを開くトリガー -->
        <button
          v-if="isBlurred && hasPhoto"
          type="button"
          class="profile-card__blur-trigger"
          :aria-label="`${name}さんの写真を鮮明に表示する条件を見る`"
          @click="onUnlockClick"
        >
          <span class="profile-card__lock-pill">
            <IconLock :size="14" :stroke-width="2" aria-hidden="true" />
            <span>本人確認で鮮明に表示</span>
          </span>
        </button>

        <!-- 下部オーバーレイ：名前・年齢/居住地 -->
        <div class="profile-card__caption" :class="{ 'is-on-empty': !hasPhoto }">
          <h2 class="profile-card__name">{{ name }}</h2>
          <p v-if="metaLine" class="profile-card__meta tabular-nums">
            <IconMapPin v-if="area" :size="14" :stroke-width="1.75" aria-hidden="true" />
            <span>{{ metaLine }}</span>
          </p>
        </div>
      </div>

      <!-- サムネイルストリップ（複数枚時のみ・44px以上タップ領域） -->
      <div v-if="photos.length > 1" class="profile-card__thumbs no-scrollbar" role="group" aria-label="プロフィール写真切替">
        <button
          v-for="(p, i) in photos"
          :key="p.id ?? i"
          type="button"
          class="profile-card__thumb"
          :class="{ 'is-active': current === i, 'photo-blurred-wrap': isBlurred }"
          :aria-label="`写真 ${i + 1}`"
          :aria-pressed="current === i"
          @click="current = i"
        >
          <img
            :src="p.image_url"
            alt=""
            class="profile-card__thumb-img"
            :class="{ 'photo-blurred-img': isBlurred }"
            loading="lazy"
          />
        </button>
      </div>
    </div>

    <!-- 後方互換の簡易サマリー（showPairs=true 時のみ） -->
    <div v-if="props.showPairs && (bio || pairs.length)" class="profile-card__summary">
      <p v-if="bio" class="profile-card__bio">{{ bio }}</p>
      <dl v-if="pairs.length" class="profile-card__pairs">
        <div v-for="[label, value] in pairs" :key="label" class="profile-card__pair">
          <dt>{{ label }}</dt>
          <dd class="tabular-nums">{{ value }}</dd>
        </div>
      </dl>
    </div>
  </div>
</template>

<style scoped>
.profile-card {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}

.profile-card__gallery {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}

.profile-card__stage {
  position: relative;
  width: 100%;
  aspect-ratio: 4 / 5;
  border-radius: var(--radius-lg);
  overflow: hidden;
  background: var(--bg-tint);
  box-shadow: var(--shadow-card);
}

.profile-card__stage.is-empty {
  display: flex;
  align-items: center;
  justify-content: center;
}

.profile-card__img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center top;
  display: block;
}

.profile-card__placeholder {
  color: var(--text-muted);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: var(--space-8);
}

.profile-card__scrim {
  position: absolute;
  inset: auto 0 0 0;
  height: 48%;
  background: linear-gradient(to top, var(--bg-overlay) 0%, transparent 100%);
  pointer-events: none;
}

.profile-card__progress {
  position: absolute;
  top: var(--space-2);
  left: var(--space-3);
  right: var(--space-3);
  z-index: 3;
  display: flex;
  gap: var(--space-1);
  pointer-events: none;
}

.profile-card__progress-seg {
  flex: 1 1 0;
  height: 3px;
  border-radius: var(--radius-pill);
  background: var(--bg-overlay);
  opacity: 0.45;
  transition: opacity var(--dur-fast) var(--ease-standard),
              background-color var(--dur-fast) var(--ease-standard);
}

.profile-card__progress-seg.is-active {
  background: var(--bg-surface);
  opacity: 0.96;
}

.profile-card__tap-zones {
  position: absolute;
  inset: 0;
  z-index: 2;
  display: grid;
  grid-template-columns: 1fr 1fr;
}

.profile-card__tap-zone {
  width: 100%;
  height: 100%;
  padding: 0;
  border: 0;
  background: transparent;
  cursor: pointer;
}

.profile-card__counter {
  position: absolute;
  top: var(--space-3);
  left: var(--space-3);
  z-index: 3;
  padding: var(--space-1) var(--space-2);
  border-radius: var(--radius-pill);
  background: var(--bg-overlay);
  color: var(--text-inverse);
  font-size: var(--text-xs);
  font-weight: 600;
  line-height: 1.2;
  pointer-events: none;
}

.profile-card__stage.has-multi .profile-card__counter,
.profile-card__stage.has-multi .profile-card__edit-btn,
.profile-card__stage.has-multi .profile-card__trust-pill--gold,
.profile-card__stage.has-multi .profile-card__verified {
  top: var(--space-5);
}

.profile-card__edit-btn {
  position: absolute;
  top: var(--space-3);
  right: var(--space-3);
  z-index: 3;
  width: var(--tap-min);
  height: var(--tap-min);
  border-radius: var(--radius-pill);
  background: var(--bg-surface);
  color: var(--text-primary);
  box-shadow: var(--shadow-card);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  text-decoration: none;
  transition: background-color var(--dur-fast) var(--ease-standard),
              color var(--dur-fast) var(--ease-standard);
}

.profile-card__edit-btn:hover {
  background: var(--brand-primary-soft);
  color: var(--brand-primary);
}

.profile-card__stage.is-gold {
  border: 1px solid var(--trust-gold-border);
}

.profile-card__trust-pill--gold {
  position: absolute;
  top: var(--space-3);
  right: var(--space-3);
  z-index: 3;
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  padding: var(--space-1) var(--space-3);
  border-radius: var(--radius-pill);
  background: var(--trust-gold-soft);
  border: 1px solid var(--trust-gold-border);
  color: var(--trust-gold-text);
  font-size: var(--text-xs);
  font-weight: 700;
  line-height: 1.25;
  box-shadow: var(--shadow-card);
  pointer-events: none;
}

.profile-card__verified {
  position: absolute;
  top: var(--space-3);
  right: var(--space-3);
  z-index: 2;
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
}

.profile-card__verified.is-coral {
  border: 1px solid var(--trust-coral-ring);
  color: var(--trust-coral-text);
  background: var(--trust-coral-soft);
}

.profile-card__blur-trigger {
  position: absolute;
  inset: 0;
  z-index: 2;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: var(--space-4);
  background: transparent;
}

.profile-card__lock-pill {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  min-height: var(--tap-min);
  padding: var(--space-2) var(--space-4);
  border-radius: var(--radius-pill);
  background: var(--bg-surface);
  color: var(--text-primary);
  font-size: var(--text-sm);
  font-weight: 600;
  box-shadow: var(--shadow-floating);
}

.profile-card__caption {
  position: absolute;
  left: var(--space-4);
  right: var(--space-4);
  bottom: var(--space-4);
  z-index: 2;
  color: var(--text-inverse);
  pointer-events: none;
}

.profile-card__caption.is-on-empty {
  color: var(--text-primary);
}

.profile-card__name {
  margin: 0;
  font-size: var(--text-2xl);
  font-weight: 700;
  line-height: 1.25;
  color: inherit;
}

.profile-card__meta {
  margin: var(--space-1) 0 0;
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  font-size: var(--text-md);
  font-weight: 500;
  line-height: 1.4;
  color: inherit;
  opacity: 0.94;
}

/* サムネイル */
.profile-card__thumbs {
  display: flex;
  gap: var(--space-2);
  overflow-x: auto;
  padding: var(--space-1) 0;
  -webkit-overflow-scrolling: touch;
}

.profile-card__thumb {
  flex: 0 0 auto;
  width: 56px;
  height: 56px;
  padding: 0;
  border: 2px solid transparent;
  border-radius: var(--radius-sm);
  overflow: hidden;
  background: var(--bg-subtle);
  transition: border-color var(--dur-fast) var(--ease-standard),
              transform var(--dur-fast) var(--ease-standard);
}

.profile-card__thumb.is-active {
  border-color: var(--brand-primary);
}

.profile-card__thumb-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center top;
  display: block;
}

/* 後方互換サマリー */
.profile-card__summary {
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  padding: var(--space-4);
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  overflow-wrap: anywhere;
}

.profile-card__bio {
  margin: 0;
  font-size: var(--text-md);
  line-height: 1.65;
  color: var(--text-primary);
  white-space: pre-wrap;
}

.profile-card__pairs {
  margin: 0;
  display: flex;
  flex-direction: column;
}

.profile-card__pair {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: var(--space-4);
  padding: var(--space-2) 0;
  border-top: 1px solid var(--border-subtle);
}

.profile-card__pair dt {
  font-size: var(--text-sm);
  font-weight: 500;
  color: var(--text-secondary);
}

.profile-card__pair dd {
  margin: 0;
  font-size: var(--text-md);
  font-weight: 600;
  color: var(--text-primary);
}
</style>
