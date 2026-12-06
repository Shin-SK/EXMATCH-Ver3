<!-- src/views/UserProfileDetail.vue -->
<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  IconAlertTriangle,
  IconCheck,
  IconChevronLeft,
  IconCircleCheck,
  IconCrown,
  IconDots,
  IconHeart,
  IconLoader2,
  IconLock,
  IconMessageCircle,
  IconRosetteDiscountCheckFilled,
  IconShieldCheck,
  IconSparkles,
  IconUserCheck,
  IconUserX,
} from '@tabler/icons-vue'
import Avatar from '@/components/Avatar.vue'
import BottomSheet from '@/components/BottomSheet.vue'
import ConfirmSheet from '@/components/ConfirmSheet.vue'
import ProfileCard from '@/components/ProfileCard.vue'
import StateFeedback from '@/components/StateFeedback.vue'
import UnlockSheet from '@/components/UnlockSheet.vue'
import {
  createReport,
  fetchLikesSent,
  fetchMatches,
  fetchProfile,
  likeUser,
  toggleBlock,
  touchFootprint,
} from '@/api'
import { useUser } from '@/stores/useUser'
import { pickUser } from '@/utils/pickAvatar'
import { useUnlockState } from '@/utils/unlockStage'

const route = useRoute()
const router = useRouter()
const userStore = useUser()
const unlockState = useUnlockState(() => userStore.me)

const uid = ref(String(route.params.uid))

const loading = ref(true)
const err = ref('')
const notFound = ref(false)
const prof = ref(null)

const isMatched = ref(false)
const isLiked = ref(false)
const isBlocked = ref(false)
const sendingLike = ref(false)
const sendingBlock = ref(false)

/* ── シート制御 ── */
const actionsSheetOpen = ref(false)
const reportSheetOpen = ref(false)
const blockConfirmOpen = ref(false)
const unlockSheetOpen = ref(false)
const unlockFeature = ref('message')
const matchSheetOpen = ref(false)

const noticeSheet = reactive({
  open: false,
  title: '',
  message: '',
  tone: 'danger',
})

function showNotice(title, message = '', tone = 'danger') {
  noticeSheet.title = title
  noticeSheet.message = message
  noticeSheet.tone = tone
  noticeSheet.open = true
}

function openUnlock(feature = 'photo') {
  unlockFeature.value = feature
  unlockSheetOpen.value = true
}

/* ── 通報フォーム ── */
const report = reactive({ reason: 'abuse', comment: '', anonymous: false })
const reportComplete = ref(false)
const sendingReport = ref(false)
const reportError = ref('')

const REASONS = [
  { val: 'abuse', label: '暴言・ハラスメント' },
  { val: 'spam', label: 'スパム行為' },
  { val: 'scam', label: '詐欺・金銭要求' },
  { val: 'harass', label: 'ストーカー・しつこい連絡' },
  { val: 'illegal', label: '違法・不適切コンテンツ' },
]

/* ── 表示用算出プロパティ ── */
const isSelf = computed(() => {
  const myId = userStore.me?.id
  const targetId = prof.value?.id
  return myId != null && targetId != null && Number(myId) === Number(targetId)
})

const hasCompatScore = computed(
  () => prof.value?.compat_score !== null && prof.value?.compat_score !== undefined,
)

const hasPartnerLciq = computed(
  () => prof.value?.lciq_score !== null && prof.value?.lciq_score !== undefined,
)

const hasMyLciq = computed(
  () => userStore.me?.lciq_score !== null && userStore.me?.lciq_score !== undefined,
)

const compatSummaryText = computed(() => {
  const score = Number(prof.value?.compat_score ?? 0)
  if (score >= 80) return '価値観のバランスがとても合いやすい相性です'
  if (score >= 60) return '会話を通して自然に距離を縮めやすい相性です'
  return 'お互いの違いを楽しみながら関係を築ける相性です'
})

const compatBarVars = computed(() => {
  const raw = Number(prof.value?.compat_score ?? 0)
  const clamped = Math.max(0, Math.min(100, raw))
  return { '--bar-pct': `${clamped}%` }
})

const compatReasons = computed(() =>
  Array.isArray(prof.value?.compat_reasons) ? prof.value.compat_reasons.slice(0, 3) : [],
)

const VALID_TIERS = new Set(['none', 'navy', 'coral', 'gold'])

const trustTier = computed(() => {
  const u = prof.value
  if (!u) return 'none'
  if (VALID_TIERS.has(u.trust_tier)) return u.trust_tier
  if (Number(u.verification_count || 0) >= 2 && u.lciq_score != null) return 'gold'
  if (Boolean(u.verification_badge) && u.lciq_score != null) return 'coral'
  if (u.nickname && u.main_area && u.bio) return 'navy'
  return 'none'
})

const trustMeta = computed(() => {
  const apiLabel = prof.value?.trust_label
  if (trustTier.value === 'gold') {
    return {
      tier: 'gold',
      icon: IconCrown,
      title: apiLabel || '独身証明・フル確認済',
      desc: '基本プロフィール・LCIQ診断・本人確認・独身証明書をすべて提出済みの信頼会員です。',
    }
  }
  if (trustTier.value === 'coral') {
    return {
      tier: 'coral',
      icon: IconRosetteDiscountCheckFilled,
      title: apiLabel || 'LCIQ・本人確認済',
      desc: '基本プロフィール・LCIQ診断・公的本人確認を完了しています。',
    }
  }
  if (trustTier.value === 'navy') {
    return {
      tier: 'navy',
      icon: IconShieldCheck,
      title: apiLabel || 'プロフィール入力済',
      desc: '基本プロフィールをすべて登録しています。',
    }
  }
  return null
})

const basicProfileRows = computed(() => {
  const u = prof.value
  if (!u) return []
  const genderMap = { male: '男性', female: '女性' }
  const rows = [
    { label: '年齢', value: u.age != null && u.age !== '' ? `${u.age}歳` : '', numeric: true },
    { label: '居住地', value: u.main_area || '', numeric: false },
    { label: '性別', value: genderMap[u.gender] || '', numeric: false },
    { label: '血液型', value: u.blood_type ? `${u.blood_type}型` : '', numeric: false },
    {
      label: 'LCIQスコア',
      value: u.lciq_score != null && u.lciq_score !== '' ? `${u.lciq_score}点` : '',
      numeric: true,
    },
    {
      label: '信頼ランク',
      value: trustMeta.value?.title || (u.verification_badge ? '本人確認済み' : ''),
      numeric: false,
    },
  ]
  return rows.filter((r) => Boolean(r.value))
})

const plusProfileItems = computed(() =>
  Array.isArray(prof.value?.plus_profile) ? prof.value.plus_profile : [],
)

const showLockedPlusProfile = computed(
  () => !isSelf.value && plusProfileItems.value.length === 0,
)

/* ── API 取得 ── */
async function checkMatched(userId) {
  const d = await fetchMatches(1, { partner_id: userId })
  const list = Array.isArray(d) ? d : d.results || []
  return list.length > 0
}

async function checkLiked(userId) {
  const d = await fetchLikesSent(1, { to_user_id: userId })
  const list = Array.isArray(d) ? d : d.results || []
  return list.length > 0
}

async function load() {
  loading.value = true
  err.value = ''
  notFound.value = false
  reportComplete.value = false
  reportError.value = ''
  try {
    const p = await fetchProfile(uid.value)
    prof.value = p
    touchFootprint(uid.value).catch(() => {})
    const [matched, liked] = await Promise.all([
      checkMatched(uid.value).catch(() => false),
      checkLiked(uid.value).catch(() => false),
    ])
    isMatched.value = matched
    isLiked.value = liked
  } catch (e) {
    if (e?.response?.status === 404) {
      notFound.value = true
      err.value = 'このプロフィールは現在表示できません。'
    } else {
      err.value = 'プロフィールの読み込みに失敗しました。通信環境をご確認のうえ再試行してください。'
    }
  } finally {
    loading.value = false
  }
}

/* ── アクション ── */
function goBack() {
  if (window.history.length > 1) {
    router.back()
  } else {
    router.push({ name: 'search' })
  }
}

async function doLike() {
  if (sendingLike.value) return
  sendingLike.value = true
  try {
    const r = await likeUser(uid.value)
    if (r?.matched) {
      isMatched.value = true
      matchSheetOpen.value = true
    } else {
      isLiked.value = true
    }
  } catch (e) {
    showNotice('いいねを送信できませんでした', e?.response?.data?.detail || 'もう一度お試しください。')
  } finally {
    sendingLike.value = false
  }
}

function goChatFromMatchSheet() {
  matchSheetOpen.value = false
  toChat()
}

function toChat() {
  if (!unlockState.value.capabilities.sendMessage) {
    openUnlock('message')
    return
  }
  router.push(`/chats/${uid.value}`)
}

function openReportFromMenu() {
  actionsSheetOpen.value = false
  reportError.value = ''
  reportSheetOpen.value = true
}

function openBlockFromMenu() {
  actionsSheetOpen.value = false
  blockConfirmOpen.value = true
}

async function confirmToggleBlock() {
  if (sendingBlock.value) return
  sendingBlock.value = true
  try {
    const r = await toggleBlock(uid.value)
    isBlocked.value = !!r.blocked
    blockConfirmOpen.value = false
    if (r.blocked) {
      await router.replace({ name: 'blocks' })
    }
  } catch (e) {
    blockConfirmOpen.value = false
    showNotice('操作を完了できませんでした', e?.response?.data?.detail || 'ブロック処理に失敗しました。')
  } finally {
    sendingBlock.value = false
  }
}

async function submitReport() {
  if (sendingReport.value || reportComplete.value) return
  sendingReport.value = true
  reportError.value = ''
  try {
    await createReport(uid.value, report.reason, report.comment || '', !!report.anonymous)
    reportComplete.value = true
  } catch (e) {
    reportError.value = e?.response?.data?.detail || '通報を送信できませんでした。'
  } finally {
    sendingReport.value = false
  }
}

onMounted(load)
watch(
  () => route.params.uid,
  (v) => {
    uid.value = String(v)
    load()
  },
)
</script>

<template>
  <div class="profile-detail" :class="{ 'has-action-bar': !loading && !err && prof && !isSelf }">
    <!-- ページヘッダー -->
    <header class="pd-header">
      <button type="button" class="pd-icon-btn" aria-label="戻る" @click="goBack">
        <IconChevronLeft :size="22" :stroke-width="1.75" aria-hidden="true" />
      </button>
      <h1 class="pd-header__title">プロフィール</h1>
      <button
        v-if="!loading && !err && prof && !isSelf"
        type="button"
        class="pd-icon-btn"
        aria-label="その他の操作"
        aria-haspopup="dialog"
        @click="actionsSheetOpen = true"
      >
        <IconDots :size="20" :stroke-width="1.75" aria-hidden="true" />
      </button>
      <span v-else class="pd-header__spacer" aria-hidden="true" />
    </header>

    <!-- 状態フィードバック -->
    <StateFeedback
      v-if="loading"
      state="loading"
      title="プロフィールを読み込んでいます…"
    />

    <StateFeedback
      v-else-if="err"
      state="error"
      :title="notFound ? '表示できません' : '読み込みに失敗しました'"
      :message="err"
      :action-label="notFound ? 'お相手を探すに戻る' : '再試行する'"
      @action="notFound ? router.push({ name: 'search' }) : load()"
    />

    <!-- メインコンテンツ -->
    <template v-else-if="prof">
      <!-- 1. 写真・基本ヒーロー -->
      <ProfileCard :user="prof" :show-pairs="false" @unlock="openUnlock('photo')" />

      <!-- 1.5 信頼ランク表示（none以外・静かで信頼感ある表現） -->
      <section
        v-if="trustMeta"
        class="pd-trust-card"
        :class="`pd-trust-card--${trustMeta.tier}`"
        aria-label="信頼ランク"
      >
        <div class="pd-trust-card__icon" aria-hidden="true">
          <component :is="trustMeta.icon" :size="20" :stroke-width="1.9" />
        </div>
        <div class="pd-trust-card__body">
          <p class="pd-trust-card__title">{{ trustMeta.title }}</p>
          <p class="pd-trust-card__desc">{{ trustMeta.desc }}</p>
        </div>
      </section>

      <!-- 2. 自己紹介カード -->
      <section class="pd-card" aria-labelledby="pd-bio-heading">
        <h2 id="pd-bio-heading" class="pd-card__title">自己紹介</h2>
        <p v-if="prof.bio && prof.bio.trim()" class="pd-bio">{{ prof.bio }}</p>
        <p v-else class="pd-muted-note">自己紹介はまだ登録されていません。</p>
      </section>

      <!-- 3. LCIQ相性レポート（UI_GUIDE §8準拠・信号機カラー不使用） -->
      <section v-if="!isSelf" class="pd-card pd-lciq" aria-labelledby="pd-lciq-heading">
        <div class="pd-lciq__head">
          <div class="pd-lciq__title-wrap">
            <span class="pd-lciq__pill">
              <span class="pd-lciq__dot" aria-hidden="true" />
              LCIQ
            </span>
            <h2 id="pd-lciq-heading" class="pd-card__title">相性レポート</h2>
          </div>
          <router-link to="/h2lciq" class="pd-lciq__help">LCIQとは</router-link>
        </div>

        <!-- 第1層：相性スコアあり -->
        <template v-if="hasCompatScore">
          <div class="pd-lciq__summary">
            <div class="pd-lciq__score-row">
              <span class="pd-lciq__score-label">相性スコア</span>
              <span class="pd-lciq__score-val tabular-nums">{{ prof.compat_score }}<small>%</small></span>
            </div>
            <div class="pd-lciq__bar-track" :style="compatBarVars" aria-hidden="true">
              <div class="pd-lciq__bar-fill" />
            </div>
            <p class="pd-lciq__copy">{{ compatSummaryText }}</p>
          </div>

          <div v-if="hasPartnerLciq" class="pd-lciq__substat">
            <span class="pd-lciq__substat-label">お相手のLCIQスコア</span>
            <span class="pd-lciq__substat-val tabular-nums">{{ prof.lciq_score }}</span>
          </div>

          <!-- 第3層：会話のきっかけ -->
          <div v-if="compatReasons.length" class="pd-lciq__reasons">
            <h3 class="pd-lciq__subhead">会話のきっかけ・相性ポイント</h3>
            <ul class="pd-lciq__reason-list">
              <li v-for="reason in compatReasons" :key="reason" class="pd-lciq__reason-item">
                <IconSparkles :size="16" :stroke-width="1.75" class="pd-lciq__reason-icon" aria-hidden="true" />
                <span>{{ reason }}</span>
              </li>
            </ul>
          </div>
        </template>

        <!-- フォールバック：相性スコア未算出（LCIQ単体あり or 未診断） -->
        <template v-else>
          <div v-if="hasPartnerLciq" class="pd-lciq__substat">
            <span class="pd-lciq__substat-label">お相手のLCIQスコア</span>
            <span class="pd-lciq__substat-val tabular-nums">{{ prof.lciq_score }}</span>
          </div>
          <p v-else class="pd-muted-note">お相手はLCIQ未診断です。</p>

          <div v-if="!hasMyLciq" class="pd-lciq__invite">
            <p class="pd-lciq__invite-text">
              LCIQ診断を登録すると、お相手との相性ガイドや会話のヒントが表示されます。
            </p>
            <router-link to="/h2lciq" class="pd-soft-btn">
              LCIQ診断について見る
            </router-link>
          </div>
        </template>
      </section>

      <!-- 4. 基本プロフィール（清潔な定義リスト） -->
      <section v-if="basicProfileRows.length" class="pd-card" aria-labelledby="pd-basic-heading">
        <h2 id="pd-basic-heading" class="pd-card__title">基本プロフィール</h2>
        <dl class="pd-dl">
          <div v-for="row in basicProfileRows" :key="row.label" class="pd-dl__row">
            <dt class="pd-dl__term">{{ row.label }}</dt>
            <dd class="pd-dl__desc" :class="{ 'tabular-nums': row.numeric }">{{ row.value }}</dd>
          </div>
        </dl>
      </section>

      <!-- 5. プラスプロフィール（解放済み / 未解放ロック案内） -->
      <section v-if="plusProfileItems.length" class="pd-card" aria-labelledby="pd-plus-heading">
        <h2 id="pd-plus-heading" class="pd-card__title">プラスプロフィール</h2>
        <dl class="pd-dl">
          <div v-for="field in plusProfileItems" :key="field.label" class="pd-dl__row">
            <dt class="pd-dl__term">{{ field.label }}</dt>
            <dd class="pd-dl__desc">{{ field.value }}</dd>
          </div>
        </dl>
      </section>

      <section v-else-if="showLockedPlusProfile" class="pd-card pd-plus-locked" aria-labelledby="pd-plus-lock-heading">
        <div class="pd-plus-locked__head">
          <h2 id="pd-plus-lock-heading" class="pd-card__title">プラスプロフィール</h2>
          <span class="pd-plus-locked__badge">
            <IconLock :size="14" :stroke-width="2" aria-hidden="true" />
            条件達成で閲覧可
          </span>
        </div>

        <div class="pd-plus-locked__masks" aria-hidden="true">
          <div class="pd-plus-locked__mask-row">
            <span class="pd-mask-bar pd-mask-bar--label" />
            <span class="pd-mask-bar pd-mask-bar--val" />
          </div>
          <div class="pd-plus-locked__mask-row">
            <span class="pd-mask-bar pd-mask-bar--label-sm" />
            <span class="pd-mask-bar pd-mask-bar--val-lg" />
          </div>
        </div>

        <p class="pd-plus-locked__copy">
          双方の本人確認・マッチ成立・お相手の公開同意・プラスプロフィールオプションのすべてが揃うと、結婚観や価値観などのプラスプロフィールを閲覧できます。
        </p>
        <router-link
          v-if="unlockState.isVerified"
          to="/plan/checkout"
          class="pd-soft-btn"
        >
          <IconSparkles :size="16" :stroke-width="1.75" aria-hidden="true" />
          <span>プラスオプションを確認する</span>
        </router-link>
        <button v-else type="button" class="pd-soft-btn" @click="openUnlock('plus')">
          <IconLock :size="16" :stroke-width="1.75" aria-hidden="true" />
          <span>解放条件を見る</span>
        </button>
      </section>
    </template>

    <!-- 下部固定アクションバー（430pxシェル幅拘束・単一主役CTA） -->
    <div v-if="!loading && !err && prof && !isSelf" class="pd-action-bar">
      <div class="pd-action-bar__inner">
        <button
          v-if="isMatched"
          type="button"
          class="pd-cta pd-cta--primary"
          @click="toChat"
        >
          <IconLock v-if="!unlockState.capabilities.sendMessage" :size="18" :stroke-width="2" aria-hidden="true" />
          <IconMessageCircle v-else :size="20" :stroke-width="1.75" aria-hidden="true" />
          <span>メッセージを送る</span>
        </button>

        <div v-else-if="isLiked" class="pd-cta pd-cta--waiting" role="status">
          <IconCheck :size="18" :stroke-width="2" aria-hidden="true" />
          <span>いいね済み・お返事待ち</span>
        </div>

        <button
          v-else
          type="button"
          class="pd-cta pd-cta--like"
          :disabled="sendingLike"
          @click="doLike"
        >
          <IconLoader2 v-if="sendingLike" :size="20" :stroke-width="2" class="pd-spin" aria-hidden="true" />
          <IconHeart v-else :size="20" :stroke-width="1.75" aria-hidden="true" />
          <span>{{ sendingLike ? '送信中…' : 'いいね！' }}</span>
        </button>
      </div>
    </div>

    <!-- その他操作シート -->
    <BottomSheet v-model="actionsSheetOpen" title="その他の操作">
      <div class="pd-menu-list">
        <button type="button" class="pd-menu-item" @click="openReportFromMenu">
          <IconAlertTriangle :size="20" :stroke-width="1.75" aria-hidden="true" />
          <span>このユーザーを通報する</span>
        </button>
        <button type="button" class="pd-menu-item pd-menu-item--danger" @click="openBlockFromMenu">
          <IconUserCheck v-if="isBlocked" :size="20" :stroke-width="1.75" aria-hidden="true" />
          <IconUserX v-else :size="20" :stroke-width="1.75" aria-hidden="true" />
          <span>{{ isBlocked ? 'ブロックを解除する' : 'このユーザーをブロックする' }}</span>
        </button>
      </div>
    </BottomSheet>

    <!-- 通報ボトムシート -->
    <BottomSheet v-model="reportSheetOpen" title="ユーザーを通報する">
      <div v-if="reportComplete" class="pd-report-done" role="status">
        <div class="pd-report-done__icon" aria-hidden="true">
          <IconCircleCheck :size="32" :stroke-width="1.75" />
        </div>
        <p class="pd-report-done__title">通報を受け付けました</p>
        <p class="pd-report-done__desc">ご報告ありがとうございます。運営チームにて内容を確認いたします。</p>
        <button type="button" class="pd-cta pd-cta--primary" @click="reportSheetOpen = false">
          閉じる
        </button>
      </div>

      <form v-else class="pd-report-form" @submit.prevent="submitReport">
        <p v-if="reportError" class="pd-report-error" role="alert">{{ reportError }}</p>

        <div class="pd-field">
          <label for="report-reason" class="pd-field__label">通報理由</label>
          <select id="report-reason" v-model="report.reason" class="form-select" required>
            <option v-for="r in REASONS" :key="r.val" :value="r.val">{{ r.label }}</option>
          </select>
        </div>

        <div class="pd-field">
          <label for="report-comment" class="pd-field__label">詳細（任意）</label>
          <textarea
            id="report-comment"
            v-model="report.comment"
            class="form-control"
            rows="3"
            placeholder="具体的な状況があればご記入ください"
          />
        </div>

        <label class="pd-checkbox-row" for="report-anon">
          <input id="report-anon" v-model="report.anonymous" type="checkbox" class="pd-checkbox" />
          <span>匿名で通報する</span>
        </label>

        <button type="submit" class="pd-cta pd-cta--primary" :disabled="sendingReport">
          <IconLoader2 v-if="sendingReport" :size="18" :stroke-width="2" class="pd-spin" aria-hidden="true" />
          <span>{{ sendingReport ? '送信中…' : '通報を送信する' }}</span>
        </button>
      </form>
    </BottomSheet>

    <!-- ブロック確認シート -->
    <ConfirmSheet
      v-model="blockConfirmOpen"
      :title="isBlocked ? 'ブロックを解除しますか？' : 'このユーザーをブロックしますか？'"
      :message="isBlocked
        ? '解除すると再びお互いのプロフィールが表示されるようになります。'
        : 'ブロックするとお互いのプロフィールやメッセージが表示されなくなります。'"
      :confirm-label="isBlocked ? 'ブロックを解除する' : 'ブロックする'"
      :tone="isBlocked ? 'primary' : 'danger'"
      :loading="sendingBlock"
      :close-on-confirm="false"
      @confirm="confirmToggleBlock"
    />

    <!-- マッチ成立祝福シート -->
    <BottomSheet
      v-model="matchSheetOpen"
      aria-label="マッチ成立"
      elevated
    >
      <div v-if="prof" class="match-celebrate">
        <div class="match-celebrate__avatar-wrap">
          <Avatar
            :src="pickUser(prof)"
            :alt="`${prof.nickname || 'お相手'}さんの写真`"
            :size="80"
            :trust-tier="trustTier"
          />
          <span class="match-celebrate__heart" aria-hidden="true">
            <IconHeart :size="16" :stroke-width="2" />
          </span>
        </div>
        <span class="match-celebrate__eyebrow">MATCHED</span>
        <h2 class="match-celebrate__title">
          {{ prof.nickname || 'お相手' }}さんとマッチしました！
        </h2>
        <p class="match-celebrate__desc">
          お互いの「いいね」が実りました。最初の一言で会話のきっかけを作ってみましょう。
        </p>
        <div class="match-celebrate__actions">
          <button type="button" class="match-celebrate__cta" @click="goChatFromMatchSheet">
            <IconMessageCircle :size="18" :stroke-width="1.8" aria-hidden="true" />
            <span>メッセージを送る</span>
          </button>
          <button type="button" class="match-celebrate__later" @click="matchSheetOpen = false">
            あとで
          </button>
        </div>
      </div>
    </BottomSheet>

    <!-- 段階的解放シート -->
    <UnlockSheet v-model="unlockSheetOpen" :feature="unlockFeature" />

    <!-- エラー通知シート -->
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
