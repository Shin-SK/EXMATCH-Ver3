<!-- src/views/MyPage.vue -->
<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  IconAward,
  IconBan,
  IconChartBar,
  IconCheck,
  IconChevronDown,
  IconChevronRight,
  IconClipboardCheck,
  IconCrown,
  IconExternalLink,
  IconFileText,
  IconHeart,
  IconHeartHandshake,
  IconHelpCircle,
  IconListCheck,
  IconLogout,
  IconPaw,
  IconPencil,
  IconShieldCheck,
  IconSparkles,
  IconUser,
  IconUserEdit,
  IconUserOff,
} from '@tabler/icons-vue'
import {
  deactivateMe,
  extractApiError,
  fetchLikesReceived,
  fetchMatches,
  fetchMe,
  fetchMyCustomFields,
  fetchProfileFields,
  fetchRecommendations,
  listVerifications,
} from '@/api'
import Avatar from '@/components/Avatar.vue'
import ConfirmSheet from '@/components/ConfirmSheet.vue'
import ProfileCard from '@/components/ProfileCard.vue'
import ProfileChecklist from '@/components/ProfileChecklist.vue'
import StateFeedback from '@/components/StateFeedback.vue'
import UnlockSheet from '@/components/UnlockSheet.vue'
import UserCardMini from '@/components/UserCardMini.vue'
import { privacyUrl, salesDisclosureUrl, termsUrl } from '@/legalLinks'
import { useAuth } from '@/stores/useAuth'
import { useUser } from '@/stores/useUser'
import { IDENTIFY_STATUS, useUnlockState } from '@/utils/unlockStage'

const router = useRouter()
const auth = useAuth()
const userStore = useUser()

const me = ref(null)
const matchCount = ref(0)
const likeCount = ref(0)
const fields = ref([])
const customValues = ref({})
const verifications = ref([])

const loading = ref(true)
const err = ref('')
const editProfileRoute = { name: 'profile-edit' }

// おすすめ
const recos = ref([])
const recoLoading = ref(false)
const recoErr = ref('')
const recoTop = computed(() => recos.value.slice(0, 6))

// 折りたたみ（Vueリアクティブ状態駆動）
const profileExpanded = ref(false)
const planExpanded = ref(false)

// 段階的解放ボトムシート
const unlockSheetOpen = ref(false)
const unlockFeature = ref('photo')

// ログアウト確認ボトムシート
const logoutConfirmOpen = ref(false)
const loggingOut = ref(false)

// 退会（アカウント削除）二重確認ボトムシート
const deactivateStep1Open = ref(false)
const deactivateStep2Open = ref(false)
const deactivating = ref(false)
const deactivateErrorSheet = ref({ open: false, message: '' })

function openUnlockSheet(feature = 'photo') {
  unlockFeature.value = feature
  unlockSheetOpen.value = true
}

const unlockState = useUnlockState(me, verifications)

const hasLciq = computed(() => {
  const score = me.value?.lciq_score
  return (score !== null && score !== undefined && String(score).trim() !== '') || Boolean(me.value?.lciq_image_url)
})

const hasSingleApproved = computed(() => {
  if (me.value?.trust_tier === 'gold' || me.value?.unlock?.trust_tier === 'gold') return true
  const rows = Array.isArray(verifications.value)
    ? verifications.value
    : (verifications.value?.results || verifications.value?.items || [])
  return rows.some((r) => r?.doc_type === 'single' && r?.status === IDENTIFY_STATUS.APPROVED)
})

const currentTrustTier = computed(() => {
  const apiTier = me.value?.trust_tier || me.value?.unlock?.trust_tier
  if (apiTier === 'gold' || apiTier === 'coral' || apiTier === 'navy' || apiTier === 'none') {
    return apiTier
  }
  if (unlockState.value.basicProfileComplete && hasLciq.value && unlockState.value.isVerified && hasSingleApproved.value) {
    return 'gold'
  }
  if (unlockState.value.basicProfileComplete && hasLciq.value && unlockState.value.isVerified) {
    return 'coral'
  }
  if (unlockState.value.basicProfileComplete) {
    return 'navy'
  }
  return 'none'
})

const trustMeta = computed(() => {
  const serverLabel = me.value?.trust_label
  const serverHint = me.value?.unlock?.trust_next_hint

  switch (currentTrustTier.value) {
    case 'gold':
      return {
        rankName: 'ゴールドランク',
        label: serverLabel || '独身証明・フル確認済',
        hint: serverHint || 'すべての信頼ステップを完了しています。お相手に最高の安心感が伝わります。',
        ctaLabel: '',
        ctaTo: null,
      }
    case 'coral':
      return {
        rankName: 'コーラルランク',
        label: serverLabel || 'LCIQ・本人確認済',
        hint: serverHint || 'あと独身証明書を提出すると、最高ランクのゴールドリングが輝きます。',
        ctaLabel: '独身証明書を提出してゴールドへ',
        ctaTo: { name: 'profile-edit', hash: '#verification' },
      }
    case 'navy':
      return {
        rankName: 'ネイビーランク',
        label: serverLabel || 'プロフィール入力済',
        hint: serverHint || 'LCIQ診断と本人確認を完了すると、コーラルリング＆おすすめ精度がアップします。',
        ctaLabel: hasLciq.value ? '本人確認書類を提出する' : 'LCIQ診断を登録する',
        ctaTo: hasLciq.value ? { name: 'profile-edit', hash: '#verification' } : { name: 'h2lciq' },
      }
    case 'none':
    default:
      return {
        rankName: 'スタートランク',
        label: serverLabel || 'これから育てよう',
        hint: serverHint || '入力・提出するほどおすすめ命中率と信頼度が上がり、アイコンのリングが育ちます。',
        ctaLabel: '基本プロフィールを入力する',
        ctaTo: { name: 'profile-edit' },
      }
  }
})

const trustSteps = computed(() => {
  const tierOrder = { none: 0, navy: 1, coral: 2, gold: 3 }
  const current = tierOrder[currentTrustTier.value] || 0
  return [
    { key: 'navy', label: '基本プロフ', ring: 'ネイビー', done: current >= 1, active: current === 0 },
    { key: 'coral', label: 'LCIQ・本人確認', ring: 'コーラル', done: current >= 2, active: current === 1 },
    { key: 'gold', label: '独身証明', ring: 'ゴールド', done: current >= 3, active: current === 2 },
  ]
})

const genderMap = { male: '男性', female: '女性' }

const lciqDisplay = computed(() => {
  const val = me.value?.lciq_score ?? me.value?.lciq
  return val != null && val !== '' ? val : '—'
})

const profileDetails = computed(() => [
  { label: '自己紹介', value: me.value?.bio || '未設定', multiline: true },
  { label: '年齢', value: me.value?.age != null ? `${me.value.age}歳` : '未設定' },
  { label: '血液型', value: me.value?.blood_type || '未設定' },
  { label: '性別', value: genderMap[me.value?.gender] || '未設定' },
  { label: 'お相手の希望', value: genderMap[me.value?.sexual_object_pref] || '未設定' },
  { label: 'メインエリア', value: me.value?.main_area || '未設定' },
])

const planDetails = computed(() => {
  const rows = [
    {
      label: 'プラン',
      value: me.value?.plan === 'standard' ? 'スタンダードプラン' : 'フリープラン',
    },
  ]
  if (me.value?.plan === 'standard' && me.value?.plan_expiry) {
    rows.push({ label: 'プラン有効期限', value: me.value.plan_expiry })
  }
  rows.push({
    label: 'プラスプロフィール',
    value: me.value?.option_expiry ? 'オプション購入済み' : 'オプション未購入',
  })
  if (me.value?.option_expiry) {
    rows.push({ label: 'オプション有効期限', value: me.value.option_expiry })
  }
  return rows
})

async function reloadRecos() {
  recoLoading.value = true
  recoErr.value = ''
  try {
    recos.value = await fetchRecommendations()
  } catch {
    recoErr.value = 'おすすめの取得に失敗しました'
  } finally {
    recoLoading.value = false
  }
}

async function handleConfirmLogout() {
  if (loggingOut.value) return
  loggingOut.value = true
  try {
    await auth.logout()
  } catch {
    // トークン破棄・遷移を継続
  } finally {
    loggingOut.value = false
    logoutConfirmOpen.value = false
  }
  await router.replace('/home')
}

function proceedToDeactivateFinal() {
  deactivateStep1Open.value = false
  deactivateStep2Open.value = true
}

async function handleConfirmDeactivate() {
  if (deactivating.value) return
  deactivating.value = true
  try {
    await deactivateMe()
    // サーバー側でトークン失効済みのため、先にローカル状態を初期化してからログアウト処理を完了させる
    auth.setToken('')
    await auth.logout().catch(() => {})
    deactivateStep2Open.value = false
    await router.replace('/home')
  } catch (e) {
    deactivateStep2Open.value = false
    deactivateErrorSheet.value = {
      open: true,
      message: extractApiError(e, '退会処理に失敗しました。時間をおいて再度お試しください。'),
    }
  } finally {
    deactivating.value = false
  }
}

async function loadPage() {
  loading.value = true
  recoLoading.value = true
  err.value = ''
  recoErr.value = ''
  try {
    const [meData, mData, lData, fieldData, custom, recoItems, verifData] = await Promise.all([
      fetchMe(),
      fetchMatches(1).catch(() => ({ results: [], count: 0 })),
      fetchLikesReceived(1).catch(() => ({ results: [], count: 0 })),
      fetchProfileFields(),
      fetchMyCustomFields(),
      fetchRecommendations().catch(() => {
        recoErr.value = 'おすすめの取得に失敗しました'
        return []
      }),
      listVerifications().catch(() => []),
    ])

    me.value = meData
    if (typeof userStore.setMe === 'function') {
      userStore.setMe(meData)
    } else {
      userStore.me = meData
    }

    fields.value = fieldData?.items ?? []
    customValues.value = custom?.values ?? {}
    verifications.value = verifData ?? []

    matchCount.value = mData?.count ?? (mData.results?.length || 0)
    likeCount.value = lData?.count ?? (lData.results?.length || 0)
    recos.value = Array.isArray(recoItems) ? recoItems : []
  } catch (e) {
    err.value = 'マイページの読み込みに失敗しました。通信環境をご確認のうえ再試行してください。'
    console.error('[MyPage]', e?.response?.status, e?.response?.data || e)
  } finally {
    loading.value = false
    recoLoading.value = false
  }
}

onMounted(loadPage)
</script>

<template>
  <div id="mypage" class="mypage">
    <!-- ページヘッダー -->
    <header class="mypage-header">
      <h1 class="mypage-header__title">マイページ</h1>
      <router-link :to="editProfileRoute" class="mypage-edit-link">
        <IconPencil :size="16" :stroke-width="1.75" aria-hidden="true" />
        <span>編集</span>
      </router-link>
    </header>

    <StateFeedback
      v-if="loading"
      state="loading"
      title="マイページを読み込んでいます…"
    />

    <StateFeedback
      v-else-if="err"
      state="error"
      title="読み込みに失敗しました"
      :message="err"
      @retry="loadPage"
    />

    <template v-else-if="me">
      <!-- 信頼ランク＆ゴールド達成ステップガイド -->
      <section
        class="mypage-trust-card"
        :class="`is-tier-${currentTrustTier}`"
        aria-label="信頼ランクとゴールド達成ガイド"
      >
        <div class="mypage-trust-head">
          <div class="mypage-trust-avatar">
            <Avatar
              :src="$avatar.user(me)"
              :alt="me.nickname || me.username || 'あなたのプロフィール写真'"
              :size="56"
              :trust-tier="currentTrustTier"
            />
          </div>

          <div class="mypage-trust-info">
            <div class="mypage-trust-badges">
              <span class="mypage-trust-pill" :class="`is-tier-${currentTrustTier}`">
                <IconCrown v-if="currentTrustTier === 'gold'" :size="13" :stroke-width="2" aria-hidden="true" />
                <IconShieldCheck v-else :size="13" :stroke-width="2" aria-hidden="true" />
                <span>{{ trustMeta.rankName }}</span>
              </span>
              <span class="mypage-trust-label">{{ trustMeta.label }}</span>
            </div>
            <p class="mypage-trust-hint">{{ trustMeta.hint }}</p>
          </div>
        </div>

        <!-- 3段階リング成長ロードマップ -->
        <ol class="mypage-trust-steps" aria-label="ゴールド達成までのステップ">
          <li
            v-for="step in trustSteps"
            :key="step.key"
            class="mypage-trust-step"
            :class="[`is-${step.key}`, { 'is-done': step.done, 'is-active': step.active }]"
          >
            <span class="mypage-trust-step__dot" aria-hidden="true">
              <IconCheck v-if="step.done" :size="12" :stroke-width="2.5" />
              <IconAward v-else-if="step.key === 'gold'" :size="12" :stroke-width="2" />
            </span>
            <span class="mypage-trust-step__text">{{ step.label }}</span>
            <span class="mypage-trust-step__ring">{{ step.ring }}</span>
          </li>
        </ol>

        <router-link
          v-if="trustMeta.ctaTo"
          :to="trustMeta.ctaTo"
          class="mypage-trust-cta"
        >
          <span>{{ trustMeta.ctaLabel }}</span>
          <IconChevronRight :size="16" :stroke-width="2" aria-hidden="true" />
        </router-link>
      </section>

      <!-- プロフィール進捗チェックリスト -->
      <ProfileChecklist
        :me="me"
        :fields="fields"
        :custom-values="customValues"
        :verifications="verifications"
      />

      <!-- プロフィールカード＆サマリー数値 -->
      <section class="mypage-hero" aria-label="プロフィール概要">
        <div class="mypage-profile-card-wrap">
          <ProfileCard :user="me" :editable="true" :edit-to="editProfileRoute" :show-pairs="false" />
        </div>

        <div class="mypage-metrics">
          <router-link :to="{ name: 'h2lciq' }" class="mypage-metric-item">
            <span class="mypage-metric-label">
              <span class="mypage-metric-dot mypage-metric-dot--lciq" aria-hidden="true" />
              <span>LCIQ</span>
            </span>
            <span class="mypage-metric-value tabular-nums">{{ lciqDisplay }}</span>
            <span class="mypage-metric-action">診断を見る</span>
          </router-link>

          <router-link :to="{ path: '/likes', query: {} }" class="mypage-metric-item">
            <span class="mypage-metric-label">
              <IconHeart :size="14" :stroke-width="2" class="mypage-metric-icon--like" aria-hidden="true" />
              <span>もらった</span>
            </span>
            <span class="mypage-metric-value tabular-nums">{{ likeCount }}</span>
            <span class="mypage-metric-action">確認する</span>
          </router-link>

          <router-link :to="{ path: '/likes', query: { tab: 'matches' } }" class="mypage-metric-item">
            <span class="mypage-metric-label">
              <IconHeartHandshake :size="14" :stroke-width="2" class="mypage-metric-icon--match" aria-hidden="true" />
              <span>マッチ</span>
            </span>
            <span class="mypage-metric-value tabular-nums">{{ matchCount }}</span>
            <span class="mypage-metric-action">一覧へ</span>
          </router-link>
        </div>
      </section>

      <!-- AI仲人あおいさんのおすすめ -->
      <section class="mypage-card mypage-recos" aria-label="AI仲人あおいさんのおすすめ">
        <div class="mypage-reco-head">
          <img src="/img/aoi-reco.svg" alt="AI仲人あおいさん" class="mypage-reco-avatar" />
          <div class="mypage-reco-title-wrap">
            <h2 class="mypage-section-title">あおいさんのおすすめ</h2>
            <p class="mypage-section-sub">価値観や回答をもとに相性の良いお相手をご案内します</p>
          </div>
        </div>

        <StateFeedback
          v-if="recoLoading"
          state="loading"
          variant="compact"
          title="おすすめを読み込んでいます…"
        />

        <StateFeedback
          v-else-if="recoErr"
          state="error"
          variant="compact"
          :message="recoErr"
          @retry="reloadRecos"
        />

        <div v-else-if="recoTop.length" class="mypage-reco-scroll no-scrollbar">
          <UserCardMini
            v-for="item in recoTop"
            :key="item.id"
            :user="item"
            :viewer-me="me"
            :size="72"
            :width="148"
            :compat-percent="item.compat_percent ?? item.compat_score"
            :compat-reasons="item.compat_reasons || []"
            :link-to="`/users/${item.id}`"
            @unlock="openUnlockSheet($event.feature)"
          />
        </div>

        <div v-else class="mypage-reco-empty">
          <p class="mypage-reco-empty__text">
            おすすめを作成中です。プロフィールを充実させるほど精度が高まります。
          </p>
          <router-link :to="editProfileRoute" class="mypage-btn-secondary">
            プロフィールを編集する
          </router-link>
        </div>

        <div class="mypage-reco-footer">
          <router-link to="/questions" class="mypage-btn-soft">
            <IconSparkles :size="18" :stroke-width="1.75" aria-hidden="true" />
            <span>質問に答えておすすめ精度を高める</span>
          </router-link>
        </div>
      </section>

      <!-- 統合メニューグループ1：活動・つながり -->
      <section class="mypage-menu-section" aria-label="活動・つながり">
        <h2 class="mypage-menu-heading">活動・つながり</h2>
        <div class="mypage-menu-group">
          <ul class="mypage-menu-list">
            <li class="mypage-menu-li">
              <router-link to="/footprints" class="mypage-menu-row">
                <IconPaw :size="20" :stroke-width="1.75" class="mypage-menu-icon" aria-hidden="true" />
                <span class="mypage-menu-label">足あと</span>
                <IconChevronRight :size="18" :stroke-width="1.75" class="mypage-menu-chevron" aria-hidden="true" />
              </router-link>
            </li>

            <li class="mypage-menu-li">
              <router-link to="/likes" class="mypage-menu-row">
                <IconHeart :size="20" :stroke-width="1.75" class="mypage-menu-icon" aria-hidden="true" />
                <span class="mypage-menu-label">いいね・マッチ一覧</span>
                <IconChevronRight :size="18" :stroke-width="1.75" class="mypage-menu-chevron" aria-hidden="true" />
              </router-link>
            </li>

            <li class="mypage-menu-li">
              <router-link to="/blocks" class="mypage-menu-row">
                <IconBan :size="20" :stroke-width="1.75" class="mypage-menu-icon" aria-hidden="true" />
                <span class="mypage-menu-label">ブロック一覧</span>
                <IconChevronRight :size="18" :stroke-width="1.75" class="mypage-menu-chevron" aria-hidden="true" />
              </router-link>
            </li>
          </ul>
        </div>
      </section>

      <!-- 統合メニューグループ2：プロフィール・診断 -->
      <section class="mypage-menu-section" aria-label="プロフィール・診断">
        <h2 class="mypage-menu-heading">プロフィール・診断</h2>
        <div class="mypage-menu-group">
          <ul class="mypage-menu-list">
            <li class="mypage-menu-li">
              <router-link to="/profile/edit" class="mypage-menu-row">
                <IconUserEdit :size="20" :stroke-width="1.75" class="mypage-menu-icon" aria-hidden="true" />
                <span class="mypage-menu-label">プロフィール編集・書類提出</span>
                <IconChevronRight :size="18" :stroke-width="1.75" class="mypage-menu-chevron" aria-hidden="true" />
              </router-link>
            </li>

            <li class="mypage-menu-li">
              <router-link to="/h2lciq" class="mypage-menu-row">
                <IconChartBar :size="20" :stroke-width="1.75" class="mypage-menu-icon" aria-hidden="true" />
                <span class="mypage-menu-label">LCIQ診断ガイド</span>
                <IconChevronRight :size="18" :stroke-width="1.75" class="mypage-menu-chevron" aria-hidden="true" />
              </router-link>
            </li>

            <li class="mypage-menu-li">
              <router-link to="/onboarding/required" class="mypage-menu-row">
                <IconClipboardCheck :size="20" :stroke-width="1.75" class="mypage-menu-icon" aria-hidden="true" />
                <span class="mypage-menu-label">おすすめ用プロフィール</span>
                <IconChevronRight :size="18" :stroke-width="1.75" class="mypage-menu-chevron" aria-hidden="true" />
              </router-link>
            </li>

            <li class="mypage-menu-li">
              <router-link to="/questions" class="mypage-menu-row">
                <IconListCheck :size="20" :stroke-width="1.75" class="mypage-menu-icon" aria-hidden="true" />
                <span class="mypage-menu-label">追加の質問</span>
                <IconChevronRight :size="18" :stroke-width="1.75" class="mypage-menu-chevron" aria-hidden="true" />
              </router-link>
            </li>

            <li class="mypage-menu-li">
              <button
                type="button"
                class="mypage-menu-row"
                :aria-expanded="profileExpanded"
                aria-controls="mypage-profile-panel"
                @click="profileExpanded = !profileExpanded"
              >
                <IconUser :size="20" :stroke-width="1.75" class="mypage-menu-icon" aria-hidden="true" />
                <span class="mypage-menu-label">あなたの基本プロフィール確認</span>
                <IconChevronDown
                  :size="18"
                  :stroke-width="1.75"
                  class="mypage-menu-chevron"
                  :class="{ 'is-open': profileExpanded }"
                  aria-hidden="true"
                />
              </button>

              <div v-show="profileExpanded" id="mypage-profile-panel" class="mypage-collapse-body">
                <dl class="mypage-dl">
                  <div
                    v-for="row in profileDetails"
                    :key="row.label"
                    class="mypage-dl-row"
                    :class="{ 'is-multiline': row.multiline }"
                  >
                    <dt class="mypage-dl-term">{{ row.label }}</dt>
                    <dd class="mypage-dl-desc">{{ row.value }}</dd>
                  </div>
                </dl>
              </div>
            </li>
          </ul>
        </div>
      </section>

      <!-- 統合メニューグループ3：プラン・サポート -->
      <section class="mypage-menu-section" aria-label="プラン・サポート">
        <h2 class="mypage-menu-heading">プラン・サポート</h2>
        <div class="mypage-menu-group">
          <ul class="mypage-menu-list">
            <li class="mypage-menu-li">
              <router-link :to="{ name: 'plan-checkout' }" class="mypage-menu-row">
                <IconCrown :size="20" :stroke-width="1.75" class="mypage-menu-icon" aria-hidden="true" />
                <span class="mypage-menu-label">プラン・お支払い</span>
                <IconChevronRight :size="18" :stroke-width="1.75" class="mypage-menu-chevron" aria-hidden="true" />
              </router-link>
            </li>

            <li class="mypage-menu-li">
              <button
                type="button"
                class="mypage-menu-row"
                :aria-expanded="planExpanded"
                aria-controls="mypage-plan-panel"
                @click="planExpanded = !planExpanded"
              >
                <IconShieldCheck :size="20" :stroke-width="1.75" class="mypage-menu-icon" aria-hidden="true" />
                <span class="mypage-menu-label">ご契約ステータス確認</span>
                <IconChevronDown
                  :size="18"
                  :stroke-width="1.75"
                  class="mypage-menu-chevron"
                  :class="{ 'is-open': planExpanded }"
                  aria-hidden="true"
                />
              </button>

              <div v-show="planExpanded" id="mypage-plan-panel" class="mypage-collapse-body">
                <dl class="mypage-dl">
                  <div v-for="row in planDetails" :key="row.label" class="mypage-dl-row">
                    <dt class="mypage-dl-term">{{ row.label }}</dt>
                    <dd class="mypage-dl-desc tabular-nums">{{ row.value }}</dd>
                  </div>
                </dl>
              </div>
            </li>

            <li class="mypage-menu-li">
              <router-link to="/contact" class="mypage-menu-row">
                <IconHelpCircle :size="20" :stroke-width="1.75" class="mypage-menu-icon" aria-hidden="true" />
                <span class="mypage-menu-label">お問い合わせ</span>
                <IconChevronRight :size="18" :stroke-width="1.75" class="mypage-menu-chevron" aria-hidden="true" />
              </router-link>
            </li>

            <li v-if="termsUrl" class="mypage-menu-li">
              <a
                :href="termsUrl"
                target="_blank"
                rel="noopener noreferrer"
                class="mypage-menu-row"
              >
                <IconFileText :size="20" :stroke-width="1.75" class="mypage-menu-icon" aria-hidden="true" />
                <span class="mypage-menu-label">利用規約</span>
                <IconExternalLink :size="16" :stroke-width="1.75" class="mypage-menu-chevron" aria-hidden="true" />
              </a>
            </li>

            <li v-if="privacyUrl" class="mypage-menu-li">
              <a
                :href="privacyUrl"
                target="_blank"
                rel="noopener noreferrer"
                class="mypage-menu-row"
              >
                <IconFileText :size="20" :stroke-width="1.75" class="mypage-menu-icon" aria-hidden="true" />
                <span class="mypage-menu-label">プライバシーポリシー</span>
                <IconExternalLink :size="16" :stroke-width="1.75" class="mypage-menu-chevron" aria-hidden="true" />
              </a>
            </li>

            <li v-if="salesDisclosureUrl" class="mypage-menu-li">
              <a
                :href="salesDisclosureUrl"
                target="_blank"
                rel="noopener noreferrer"
                class="mypage-menu-row"
              >
                <IconFileText :size="20" :stroke-width="1.75" class="mypage-menu-icon" aria-hidden="true" />
                <span class="mypage-menu-label">特定商取引法に基づく表示</span>
                <IconExternalLink :size="16" :stroke-width="1.75" class="mypage-menu-chevron" aria-hidden="true" />
              </a>
            </li>

            <li class="mypage-menu-li">
              <button
                type="button"
                class="mypage-menu-row mypage-menu-row--danger"
                @click="logoutConfirmOpen = true"
              >
                <IconLogout :size="20" :stroke-width="1.75" class="mypage-menu-icon--danger" aria-hidden="true" />
                <span class="mypage-menu-label">ログアウト</span>
              </button>
            </li>

            <li class="mypage-menu-li">
              <button
                type="button"
                class="mypage-menu-row mypage-menu-row--withdraw"
                @click="deactivateStep1Open = true"
              >
                <IconUserOff :size="18" :stroke-width="1.75" class="mypage-menu-icon--withdraw" aria-hidden="true" />
                <span class="mypage-menu-label mypage-menu-label--withdraw">退会（アカウント削除）</span>
              </button>
            </li>
          </ul>
        </div>
      </section>
    </template>

    <!-- 段階的機能解放シート -->
    <UnlockSheet
      v-model="unlockSheetOpen"
      :me="me"
      :verifications="verifications"
      :feature="unlockFeature"
    />

    <!-- ログアウト確認シート -->
    <ConfirmSheet
      v-model="logoutConfirmOpen"
      tone="danger"
      title="ログアウトしますか？"
      message="ログアウト後も、登録したメールアドレスとパスワードでいつでも再ログインできます。"
      confirm-label="ログアウトする"
      cancel-label="キャンセル"
      :loading="loggingOut"
      :close-on-confirm="false"
      @confirm="handleConfirmLogout"
    />

    <!-- 退会 1段目：削除内容の誠実な案内 -->
    <ConfirmSheet
      v-model="deactivateStep1Open"
      tone="warning"
      title="退会（アカウント削除）のお手続き"
      message="退会すると、プロフィール・写真・提出済みの各種証明書・トーク履歴などのアカウント情報が削除され、元に戻すことはできません。&#10;有料プランをご利用中の場合は、事前にご契約状況をご確認ください。"
      confirm-label="次へ進む"
      cancel-label="キャンセル"
      @confirm="proceedToDeactivateFinal"
    />

    <!-- 退会 2段目：最終確認 -->
    <ConfirmSheet
      v-model="deactivateStep2Open"
      tone="danger"
      title="本当に退会しますか？"
      message="この操作は取り消せません。よろしければ「退会を確定する」を押してください。"
      confirm-label="退会を確定する"
      cancel-label="キャンセル"
      :loading="deactivating"
      :close-on-confirm="false"
      @confirm="handleConfirmDeactivate"
    />

    <!-- 退会エラー案内シート -->
    <ConfirmSheet
      v-model="deactivateErrorSheet.open"
      mode="alert"
      tone="danger"
      title="退会処理を完了できませんでした"
      :message="deactivateErrorSheet.message"
      confirm-label="閉じる"
    />
  </div>
</template>

<style scoped>
.mypage-menu-row--withdraw {
  color: var(--text-muted);
}

.mypage-menu-icon--withdraw {
  color: var(--text-muted);
  flex-shrink: 0;
}

.mypage-menu-label--withdraw {
  font-size: var(--text-sm);
  font-weight: 500;
  color: var(--text-muted);
}

.mypage-menu-row--withdraw:hover .mypage-menu-icon--withdraw,
.mypage-menu-row--withdraw:hover .mypage-menu-label--withdraw {
  color: var(--status-danger);
}
</style>
