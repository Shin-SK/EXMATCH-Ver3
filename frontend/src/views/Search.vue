<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  IconAdjustmentsHorizontal,
  IconLoader2,
  IconLock,
  IconMapPin,
  IconRosetteDiscountCheckFilled,
  IconSearch,
  IconShieldCheck,
  IconSparkles,
  IconUser,
  IconX,
} from '@tabler/icons-vue'
import {
  fetchLikesSent,
  fetchMatches,
  fetchProfiles,
  fetchRecommendations,
  likeUser,
} from '@/api'
import BottomSheet from '@/components/BottomSheet.vue'
import ConfirmSheet from '@/components/ConfirmSheet.vue'
import StateFeedback from '@/components/StateFeedback.vue'
import UnlockSheet from '@/components/UnlockSheet.vue'
import UserCard from '@/components/UserCard.vue'
import { usePagedList } from '@/composables/usePagedList'
import { useUser } from '@/stores/useUser'
import { pickUser } from '@/utils/pickAvatar'
import { shouldBlurProfilePhoto, useUnlockState } from '@/utils/unlockStage'

const router = useRouter()
const userStore = useUser()
const unlockState = useUnlockState(() => userStore.me)

/* ── フィルター状態 ── */
const f = reactive({
  radius: '',
  lat: '',
  lon: '',
  q: '',
  gender: '',
  plan: '',
  has_image: false,
  verified: false,
  age_min: '',
  age_max: '',
  area: '',
  lciq_min: '',
  lciq_max: '',
})

const distanceOptions = [
  { label: '指定なし', value: '' },
  { label: '5km', value: '5' },
  { label: '10km', value: '10' },
  { label: '30km', value: '30' },
  { label: '50km+', value: '50' },
]

const genderOptions = [
  { label: '指定なし', value: '' },
  { label: '男性', value: 'male' },
  { label: '女性', value: 'female' },
]

const lciqOptions = [
  { label: '指定なし', min: '', max: '' },
  { label: '〜50点', min: '', max: '50' },
  { label: '51〜70点', min: '51', max: '70' },
  { label: '71〜90点', min: '71', max: '90' },
  { label: '91〜100点', min: '91', max: '100' },
]

const AGE_MIN = 18
const AGE_MAX = 60
const ageMin = ref(AGE_MIN)
const ageMax = ref(AGE_MAX)
const selectedDistance = ref('')
const selectedLciq = ref('指定なし')
const locating = ref(false)
const located = ref(false)

/* ── シート・通知状態 ── */
const sheetOpen = ref(false)
const unlockSheetOpen = ref(false)
const unlockFeature = ref('photo')
const unlockBannerDismissed = ref(false)
const noticeSheet = reactive({
  open: false,
  title: '',
  message: '',
  tone: 'primary',
})

function showNotice(title, message = '', tone = 'primary') {
  noticeSheet.title = title
  noticeSheet.message = message
  noticeSheet.tone = tone
  noticeSheet.open = true
}

function openUnlockSheet(feature = 'photo') {
  unlockFeature.value = feature
  unlockSheetOpen.value = true
}

/* ── あなたへのおすすめ（最上部スナップ横スクロール） ── */
const recos = ref([])
const recoLoading = ref(true)
const recoImgFailed = ref(new Set())

async function loadRecommendations() {
  recoLoading.value = true
  try {
    const items = await fetchRecommendations()
    recos.value = Array.isArray(items) ? items.slice(0, 12) : []
  } catch {
    recos.value = []
  } finally {
    recoLoading.value = false
  }
}

function recoCompatLabel(item) {
  const val = item?.compat_percent ?? item?.compat_score ?? null
  if (val !== null && val !== undefined) return `相性 ${val}%`
  if (item?.lciq_score != null) return `LCIQ ${item.lciq_score}`
  return ''
}

function recoFirstReason(item) {
  const list = Array.isArray(item?.compat_reasons) ? item.compat_reasons : []
  if (!list.length) return ''
  const first = list[0]
  if (typeof first === 'string') return first
  return first?.label || first?.detail || ''
}

function recoMetaLine(item) {
  const ageStr = item?.age != null && item?.age !== '' ? `${item.age}歳` : ''
  const areaStr = item?.main_area || ''
  return [ageStr, areaStr].filter(Boolean).join('・')
}

function markRecoImgFailed(id) {
  recoImgFailed.value = new Set([...recoImgFailed.value, id])
}

function isRecoBlurred(item) {
  return shouldBlurProfilePhoto(item, userStore.me)
}

/* ── 距離・年齢・LCIQ 操作 ── */
function selectDistance(val) {
  selectedDistance.value = val
  f.radius = val
  if (val && !located.value) locate()
}

function locate() {
  if (!navigator.geolocation) {
    showNotice('位置情報が利用できません', 'ブラウザの位置情報設定をご確認ください。', 'warning')
    selectedDistance.value = ''
    f.radius = ''
    return
  }
  locating.value = true
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      f.lat = String(pos.coords.latitude)
      f.lon = String(pos.coords.longitude)
      located.value = true
      locating.value = false
    },
    () => {
      locating.value = false
      selectedDistance.value = ''
      f.radius = ''
      showNotice('位置情報を取得できませんでした', 'エリア名やその他の条件で絞り込みをお試しください。', 'warning')
    },
    { enableHighAccuracy: false, timeout: 6000 },
  )
}

const ageLabel = computed(() => {
  if (ageMin.value === AGE_MIN && ageMax.value === AGE_MAX) return '指定なし'
  if (ageMax.value === AGE_MAX) return `${ageMin.value}歳〜`
  if (ageMin.value === AGE_MIN) return `〜${ageMax.value}歳`
  return `${ageMin.value}〜${ageMax.value}歳`
})

const ageRangeVars = computed(() => {
  const lo = ((ageMin.value - AGE_MIN) / (AGE_MAX - AGE_MIN)) * 100
  const hi = ((ageMax.value - AGE_MIN) / (AGE_MAX - AGE_MIN)) * 100
  return {
    '--range-lo': `${lo}%`,
    '--range-width': `${hi - lo}%`,
  }
})

function onAgeMinInput(e) {
  let v = Number(e.target.value)
  if (v > ageMax.value) v = ageMax.value
  ageMin.value = v
  f.age_min = v === AGE_MIN ? '' : String(v)
}

function onAgeMaxInput(e) {
  let v = Number(e.target.value)
  if (v < ageMin.value) v = ageMin.value
  ageMax.value = v
  f.age_max = v === AGE_MAX ? '' : String(v)
}

const genderLabel = computed(() => genderOptions.find((g) => g.value === f.gender)?.label || '')

function selectLciq(opt) {
  selectedLciq.value = opt.label
  f.lciq_min = opt.min
  f.lciq_max = opt.max
}

const activeChips = computed(() => {
  const arr = []
  if (selectedDistance.value) {
    arr.push({
      key: 'distance',
      label: distanceOptions.find((d) => d.value === selectedDistance.value)?.label,
    })
  }
  if (ageLabel.value !== '指定なし') arr.push({ key: 'age', label: ageLabel.value })
  if (f.gender) arr.push({ key: 'gender', label: genderLabel.value })
  if (selectedLciq.value !== '指定なし') arr.push({ key: 'lciq', label: `LCIQ ${selectedLciq.value}` })
  if (f.has_image) arr.push({ key: 'has_image', label: '写真あり' })
  if (f.verified) arr.push({ key: 'verified', label: '本人確認済み' })
  if (f.area) arr.push({ key: 'area', label: f.area })
  if (f.q) arr.push({ key: 'q', label: f.q })
  return arr
})

const showRecommendations = computed(
  () => activeChips.value.length === 0 && (recoLoading.value || recos.value.length > 0),
)

function buildParams() {
  const p = {}
  if (f.radius && f.lat && f.lon) {
    p.radius = f.radius
    p.lat = f.lat
    p.lon = f.lon
  }
  if (f.q) p.q = f.q
  if (f.gender) p.gender = f.gender
  if (f.has_image) p.has_image = '1'
  if (f.verified) p.verified = '1'
  if (f.age_min) p.age_min = f.age_min
  if (f.age_max) p.age_max = f.age_max
  if (f.area) p.area = f.area
  if (f.lciq_min) p.lciq_min = f.lciq_min
  if (f.lciq_max) p.lciq_max = f.lciq_max
  return p
}

/* ── ページネーション（usePagedList + 初回0人フラッシュ防止） ── */
const paged = usePagedList(
  (pageNum, params) => fetchProfiles(params, pageNum),
  {
    getKey: (item) => item?.id,
    errorMessage: 'お相手の読み込みに失敗しました。通信環境をご確認のうえ再試行してください。',
  },
)

const initialized = ref(false)

const viewFeedbackState = computed(() => {
  if (!initialized.value) return 'loading'
  return paged.feedbackState.value
})

async function search() {
  try {
    return await paged.refresh(buildParams())
  } finally {
    initialized.value = true
  }
}

function removeChip(key) {
  switch (key) {
    case 'distance':
      selectedDistance.value = ''
      f.radius = ''
      break
    case 'age':
      ageMin.value = AGE_MIN
      ageMax.value = AGE_MAX
      f.age_min = ''
      f.age_max = ''
      break
    case 'gender':
      f.gender = ''
      break
    case 'lciq':
      selectedLciq.value = '指定なし'
      f.lciq_min = ''
      f.lciq_max = ''
      break
    case 'has_image':
      f.has_image = false
      break
    case 'verified':
      f.verified = false
      break
    case 'area':
      f.area = ''
      break
    case 'q':
      f.q = ''
      break
  }
  search()
}

function resetAll() {
  Object.assign(f, {
    radius: '',
    lat: '',
    lon: '',
    q: '',
    gender: '',
    plan: '',
    has_image: false,
    verified: false,
    age_min: '',
    age_max: '',
    area: '',
    lciq_min: '',
    lciq_max: '',
  })
  selectedDistance.value = ''
  selectedLciq.value = '指定なし'
  ageMin.value = AGE_MIN
  ageMax.value = AGE_MAX
  located.value = false
}

function clearAllAndSearch() {
  resetAll()
  search()
}

function applySheet() {
  sheetOpen.value = false
  search()
}

/* ── マッチ・いいね状態 ── */
const matchedSet = ref(new Set())
const likedSet = ref(new Set())
const likingSet = ref(new Set())

async function buildMatchedSet(limitPages = 5) {
  const s = new Set()
  for (let p = 1; p <= limitPages; p++) {
    const d = await fetchMatches(p)
    const rows = Array.isArray(d) ? d : d.results || []
    rows.forEach((r) => {
      const uid = r.partner?.id || r.user?.id
      if (uid) s.add(Number(uid))
    })
    if (!d?.next) break
  }
  matchedSet.value = s
}

async function buildLikedSet(limitPages = 5) {
  try {
    const s = new Set()
    for (let p = 1; p <= limitPages; p++) {
      const d = await fetchLikesSent(p)
      const rows = Array.isArray(d) ? d : d.results || []
      rows.forEach((r) => {
        const uid = r.to_user?.id || r.user?.id
        if (uid) s.add(Number(uid))
      })
      if (!d?.next) break
    }
    likedSet.value = s
  } catch {
    // いいね一覧の事前取得に失敗しても検索自体は継続する
  }
}

async function like(uid) {
  const id = Number(uid)
  if (likingSet.value.has(id)) return
  likingSet.value = new Set([...likingSet.value, id])
  try {
    const r = await likeUser(id)
    if (r?.matched) {
      matchedSet.value = new Set([...matchedSet.value, id])
    } else {
      likedSet.value = new Set([...likedSet.value, id])
    }
  } catch {
    showNotice('いいねを送信できませんでした', '通信環境をご確認のうえ、もう一度お試しください。', 'danger')
  } finally {
    const next = new Set(likingSet.value)
    next.delete(id)
    likingSet.value = next
  }
}

const showUnlockCard = computed(
  () => Boolean(userStore.me) && !unlockState.value.isVerified && !unlockBannerDismissed.value,
)

const unlockCardHeadline = computed(() => {
  if (!unlockState.value.basicProfileComplete) {
    const missingCount = unlockState.value.missingBasicFields.length
    return missingCount > 0
      ? `まずは自由に閲覧できます（プロフあと${missingCount}項目＋本人確認で写真・トーク解放）`
      : 'まずは自由に閲覧できます（プロフィールと本人確認で写真・トーク解放）'
  }
  return unlockState.value.nextStep?.title || '本人確認を完了すると鮮明な写真とトークが解放されます'
})

const unlockCardFeature = computed(() =>
  unlockState.value.basicProfileComplete ? 'photo' : 'general',
)

onMounted(async () => {
  await Promise.all([
    loadRecommendations(),
    search(),
    buildMatchedSet().catch(() => {}),
    buildLikedSet(),
  ])
})
</script>

<template>
  <div class="search-page">
    <!-- ヘッダー -->
    <header class="search-header">
      <div class="search-header__title-group">
        <h1 class="search-header__title">お相手を探す</h1>
        <span
          v-if="initialized && !paged.loading.value && !paged.error.value"
          class="search-header__count tabular-nums"
        >
          {{ paged.totalCount.value }}人
        </span>
      </div>

      <button
        type="button"
        class="search-filter-trigger"
        :class="{ 'is-filtered': activeChips.length > 0 }"
        aria-haspopup="dialog"
        @click="sheetOpen = true"
      >
        <IconAdjustmentsHorizontal :size="18" :stroke-width="1.75" aria-hidden="true" />
        <span>絞り込み</span>
        <span v-if="activeChips.length" class="search-filter-trigger__badge tabular-nums">
          {{ activeChips.length }}
        </span>
      </button>
    </header>

    <!-- 段階的機能解放のコンパクト案内カード（未本人確認時のみ・折りたたみ可） -->
    <section v-if="showUnlockCard" class="search-unlock-card" aria-label="本人確認のご案内">
      <div class="search-unlock-card__icon" aria-hidden="true">
        <IconShieldCheck :size="20" :stroke-width="1.75" />
      </div>
      <div class="search-unlock-card__body">
        <p class="search-unlock-card__title">
          {{ unlockCardHeadline }}
        </p>
        <button
          type="button"
          class="search-unlock-card__action"
          @click="openUnlockSheet(unlockCardFeature)"
        >
          {{ unlockState.nextStep?.ctaLabel || '解放ステップを見る' }}
        </button>
      </div>
      <button
        type="button"
        class="search-unlock-card__dismiss"
        aria-label="案内を閉じる"
        @click="unlockBannerDismissed = true"
      >
        <IconX :size="18" :stroke-width="1.75" aria-hidden="true" />
      </button>
    </section>

    <!-- アクティブフィルターチップ -->
    <div v-if="activeChips.length" class="search-active-chips no-scrollbar" aria-label="適用中の条件">
      <button
        v-for="chip in activeChips"
        :key="chip.key"
        type="button"
        class="search-active-chip"
        :aria-label="`${chip.label} を解除`"
        @click="removeChip(chip.key)"
      >
        <span>{{ chip.label }}</span>
        <IconX :size="14" :stroke-width="2" aria-hidden="true" />
      </button>
      <button
        v-if="activeChips.length > 1"
        type="button"
        class="search-clear-all"
        @click="clearAllAndSearch"
      >
        すべてクリア
      </button>
    </div>

    <!-- 最上部：あなたへのおすすめ（フィルタ未適用時のみ表示・大きめスナップ横スクロール） -->
    <section
      v-if="showRecommendations"
      class="search-reco"
      aria-labelledby="search-reco-heading"
    >
      <div class="search-section-head">
        <div class="search-section-head__lead">
          <IconSparkles :size="18" :stroke-width="1.75" class="search-reco__sparkle" aria-hidden="true" />
          <h2 id="search-reco-heading" class="search-section-head__title">あなたへのおすすめ</h2>
        </div>
        <span v-if="!recoLoading && recos.length" class="search-section-head__badge tabular-nums">
          相性順・{{ recos.length }}人
        </span>
      </div>

      <!-- おすすめスケルトン -->
      <div
        v-if="recoLoading"
        class="search-reco-track no-scrollbar"
        role="status"
        aria-live="polite"
        aria-label="おすすめのお相手を読み込んでいます"
      >
        <div v-for="n in 2" :key="n" class="search-reco-card search-reco-card--skeleton" aria-hidden="true">
          <div class="search-shimmer search-reco-card__media" />
          <div class="search-reco-card__body">
            <div class="search-shimmer search-skeleton-line search-skeleton-line--title" />
            <div class="search-shimmer search-skeleton-line search-skeleton-line--sub" />
          </div>
        </div>
      </div>

      <!-- おすすめ横スクロールカード -->
      <div v-else class="search-reco-track no-scrollbar">
        <article
          v-for="item in recos"
          :key="item.id"
          class="search-reco-card"
        >
          <div
            class="search-reco-card__media"
            :class="{ 'photo-blurred-wrap': isRecoBlurred(item) }"
          >
            <button
              v-if="isRecoBlurred(item)"
              type="button"
              class="search-reco-card__media-btn"
              :aria-label="`${item.nickname || '会員'}さんの写真を鮮明に表示する条件を見る`"
              @click="openUnlockSheet('photo')"
            >
              <img
                v-if="pickUser(item) && !recoImgFailed.has(item.id)"
                :src="pickUser(item)"
                :alt="`${item.nickname || '会員'}さんのプロフィール写真`"
                class="search-reco-card__img photo-blurred-img"
                loading="lazy"
                @error="markRecoImgFailed(item.id)"
              />
              <div v-else class="search-reco-card__placeholder" aria-hidden="true">
                <IconUser :size="48" :stroke-width="1.4" />
              </div>
              <span class="search-reco-card__lock-bar" aria-hidden="true">
                <span class="search-reco-card__lock-pill">
                  <IconLock :size="14" :stroke-width="2" />
                  <span>本人確認で鮮明に</span>
                </span>
              </span>
            </button>

            <router-link
              v-else
              :to="`/users/${item.id}`"
              class="search-reco-card__media-link"
              :aria-label="`${item.nickname || '会員'}さんのプロフィールを見る`"
            >
              <img
                v-if="pickUser(item) && !recoImgFailed.has(item.id)"
                :src="pickUser(item)"
                :alt="`${item.nickname || '会員'}さんのプロフィール写真`"
                class="search-reco-card__img"
                loading="lazy"
                @error="markRecoImgFailed(item.id)"
              />
              <div v-else class="search-reco-card__placeholder" aria-hidden="true">
                <IconUser :size="48" :stroke-width="1.4" />
              </div>
            </router-link>

            <span v-if="recoCompatLabel(item)" class="search-reco-card__compat tabular-nums">
              <span class="search-reco-card__compat-dot" aria-hidden="true" />
              {{ recoCompatLabel(item) }}
            </span>

            <span
              v-if="item.verification_badge"
              class="search-reco-card__verified"
              title="本人確認済み"
              aria-label="本人確認済み"
            >
              <IconRosetteDiscountCheckFilled :size="16" aria-hidden="true" />
            </span>
          </div>

          <router-link :to="`/users/${item.id}`" class="search-reco-card__body">
            <div class="search-reco-card__heading">
              <span class="search-reco-card__name">{{ item.nickname || item.username || '会員' }}</span>
              <span v-if="recoMetaLine(item)" class="search-reco-card__meta tabular-nums">
                {{ recoMetaLine(item) }}
              </span>
            </div>
            <p class="search-reco-card__reason">
              <IconSparkles v-if="recoFirstReason(item)" :size="14" :stroke-width="1.75" class="search-reco-card__reason-icon" aria-hidden="true" />
              <span>{{ recoFirstReason(item) || (item.bio || 'プロフィールを見る') }}</span>
            </p>
          </router-link>
        </article>
      </div>
    </section>

    <!-- メイン一覧見出し（おすすめ表示時のみ区切り見出しを表示） -->
    <div v-if="showRecommendations && viewFeedbackState !== 'empty'" class="search-section-head">
      <h2 class="search-section-head__title">お相手一覧</h2>
    </div>

    <!-- 1カラム大判スケルトン（Loading） -->
    <div
      v-if="viewFeedbackState === 'loading'"
      class="search-feed"
      role="status"
      aria-live="polite"
      aria-label="お相手を探しています…"
    >
      <div v-for="n in 2" :key="n" class="search-skeleton-card" aria-hidden="true">
        <div class="search-shimmer search-skeleton-card__media" />
        <div class="search-skeleton-card__body">
          <div class="search-shimmer search-skeleton-line search-skeleton-line--title" />
          <div class="search-shimmer search-skeleton-line search-skeleton-line--sub" />
          <div class="search-shimmer search-skeleton-cta" />
        </div>
      </div>
    </div>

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
      title="条件に合うお相手が見つかりませんでした"
      message="検索条件を少し広げると、新しい出会いが見つかります。"
      action-label="条件を変更する"
      :icon="IconSearch"
      @action="sheetOpen = true"
    />

    <!-- 1カラム大判縦フィード -->
    <template v-else>
      <div class="search-feed">
        <UserCard
          v-for="profile in paged.items.value"
          :key="profile.id"
          :user="profile"
          variant="feed"
          :matched="matchedSet.has(profile.id)"
          :liked="likedSet.has(profile.id)"
          :liking="likingSet.has(profile.id)"
          @like="like"
          @message="router.push(`/chats/${$event}`)"
          @unlock="openUnlockSheet($event.feature)"
        />
      </div>

      <!-- 追加読み込み -->
      <div v-if="paged.hasNext.value || paged.error.value" class="search-more-wrap">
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
          class="search-more-btn"
          :disabled="paged.loadingMore.value"
          @click="paged.loadMore()"
        >
          <IconLoader2 v-if="paged.loadingMore.value" :size="18" :stroke-width="2" class="search-spin" aria-hidden="true" />
          <span>{{ paged.loadingMore.value ? '読み込み中…' : 'もっと見る' }}</span>
        </button>
      </div>
    </template>

    <!-- 絞り込みボトムシート（共通 BottomSheet） -->
    <BottomSheet v-model="sheetOpen" title="絞り込み条件" close-label="絞り込みを閉じる">
      <div class="search-filter-sections">
        <!-- 距離 -->
        <section class="search-filter-sec">
          <div class="search-filter-label">
            <IconMapPin :size="16" :stroke-width="1.75" aria-hidden="true" />
            <span>距離</span>
            <span v-if="locating" class="search-filter-status">
              <IconLoader2 :size="14" :stroke-width="2" class="search-spin" aria-hidden="true" />
              取得中…
            </span>
          </div>
          <div class="search-chips">
            <button
              v-for="d in distanceOptions"
              :key="d.value"
              type="button"
              class="search-chip"
              :class="{ 'is-active': selectedDistance === d.value }"
              :aria-pressed="selectedDistance === d.value"
              @click="selectDistance(d.value)"
            >
              {{ d.label }}
            </button>
          </div>
        </section>

        <!-- 年齢 -->
        <section class="search-filter-sec">
          <div class="search-filter-label">
            <span>年齢</span>
            <span class="search-filter-value tabular-nums">{{ ageLabel }}</span>
          </div>
          <div class="search-range" :style="ageRangeVars">
            <div class="search-range__track" aria-hidden="true">
              <div class="search-range__fill" />
            </div>
            <input
              type="range"
              class="search-range__input"
              aria-label="最小年齢"
              :min="AGE_MIN"
              :max="AGE_MAX"
              :value="ageMin"
              @input="onAgeMinInput"
            />
            <input
              type="range"
              class="search-range__input"
              aria-label="最大年齢"
              :min="AGE_MIN"
              :max="AGE_MAX"
              :value="ageMax"
              @input="onAgeMaxInput"
            />
          </div>
        </section>

        <!-- 性別 -->
        <section class="search-filter-sec">
          <div class="search-filter-label">性別</div>
          <div class="search-chips">
            <button
              v-for="g in genderOptions"
              :key="g.value"
              type="button"
              class="search-chip"
              :class="{ 'is-active': f.gender === g.value }"
              :aria-pressed="f.gender === g.value"
              @click="f.gender = g.value"
            >
              {{ g.label }}
            </button>
          </div>
        </section>

        <!-- LCIQスコア -->
        <section class="search-filter-sec">
          <div class="search-filter-label">LCIQスコア</div>
          <div class="search-chips">
            <button
              v-for="opt in lciqOptions"
              :key="opt.label"
              type="button"
              class="search-chip tabular-nums"
              :class="{ 'is-active': selectedLciq === opt.label }"
              :aria-pressed="selectedLciq === opt.label"
              @click="selectLciq(opt)"
            >
              {{ opt.label }}
            </button>
          </div>
        </section>

        <!-- こだわり -->
        <section class="search-filter-sec">
          <div class="search-filter-label">こだわり</div>
          <div class="search-chips">
            <button
              type="button"
              class="search-chip"
              :class="{ 'is-active': f.has_image }"
              :aria-pressed="f.has_image"
              @click="f.has_image = !f.has_image"
            >
              写真あり
            </button>
            <button
              type="button"
              class="search-chip"
              :class="{ 'is-active': f.verified }"
              :aria-pressed="f.verified"
              @click="f.verified = !f.verified"
            >
              本人確認済み
            </button>
          </div>
        </section>

        <!-- エリア -->
        <section class="search-filter-sec">
          <label for="search-area-input" class="search-filter-label">エリア</label>
          <input
            id="search-area-input"
            v-model="f.area"
            type="text"
            class="search-input"
            placeholder="渋谷、大阪など"
          />
        </section>

        <!-- キーワード -->
        <section class="search-filter-sec">
          <label for="search-keyword-input" class="search-filter-label">キーワード</label>
          <div class="search-input-wrap">
            <IconSearch :size="18" :stroke-width="1.75" class="search-input-icon" aria-hidden="true" />
            <input
              id="search-keyword-input"
              v-model="f.q"
              type="search"
              enterkeyhint="search"
              class="search-input has-icon"
              placeholder="ニックネーム / 自己紹介"
              @keydown.enter.prevent="applySheet"
            />
          </div>
        </section>
      </div>

      <template #footer>
        <div class="search-sheet-actions">
          <button type="button" class="search-btn-reset" @click="resetAll">リセット</button>
          <button type="button" class="search-btn-apply" @click="applySheet">この条件で検索</button>
        </div>
      </template>
    </BottomSheet>

    <!-- 段階的機能解放シート -->
    <UnlockSheet v-model="unlockSheetOpen" :feature="unlockFeature" />

    <!-- 通知シート -->
    <ConfirmSheet
      v-model="noticeSheet.open"
      mode="alert"
      :tone="noticeSheet.tone"
      :title="noticeSheet.title"
      :message="noticeSheet.message"
      confirm-label="閉じる"
    />
  </div>
</template>
