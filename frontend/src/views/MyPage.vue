<!-- src/views/MyPage.vue -->
<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  IconBan,
  IconChartBar,
  IconChevronDown,
  IconChevronRight,
  IconCrown,
  IconHeart,
  IconHeartHandshake,
  IconHelpCircle,
  IconMail,
  IconPaw,
  IconPencil,
  IconSearch,
  IconSparkles,
  IconUser,
  IconUsers,
} from '@tabler/icons-vue'
import {
  fetchLikesReceived,
  fetchLikesSent,
  fetchMatches,
  fetchMe,
  fetchMyCustomFields,
  fetchProfileFields,
  fetchRecommendations,
} from '@/api'
import ProfileCard from '@/components/ProfileCard.vue'
import ProfileChecklist from '@/components/ProfileChecklist.vue'
import StateFeedback from '@/components/StateFeedback.vue'
import UnlockSheet from '@/components/UnlockSheet.vue'
import UserCard from '@/components/UserCard.vue'
import UserCardMini from '@/components/UserCardMini.vue'
import { useProfiles } from '@/stores/useProfiles'
import { useUser } from '@/stores/useUser'

const router = useRouter()
const profiles = useProfiles()
const userStore = useUser()

const me = ref(null)
const matched = ref([])
const matchCount = ref(0)
const likesTop = ref([])
const likeCount = ref(0)
const likesSentTop = ref([])
const likesSentCount = ref(0)
const fields = ref([])
const customValues = ref({})

const loading = ref(true)
const err = ref('')
const activeTab = ref('matched')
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

function openUnlockSheet(feature = 'photo') {
  unlockFeature.value = feature
  unlockSheetOpen.value = true
}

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

async function loadPage() {
  loading.value = true
  recoLoading.value = true
  err.value = ''
  recoErr.value = ''
  try {
    const [meData, mData, lData, lSentData, fieldData, custom, recoItems] = await Promise.all([
      fetchMe(),
      fetchMatches(1),
      fetchLikesReceived(1),
      fetchLikesSent(1).catch(() => ({ results: [], count: 0 })),
      fetchProfileFields(),
      fetchMyCustomFields(),
      fetchRecommendations().catch(() => {
        recoErr.value = 'おすすめの取得に失敗しました'
        return []
      }),
    ])

    me.value = meData
    userStore.me = meData

    fields.value = fieldData?.items ?? []
    customValues.value = custom?.values ?? {}

    // マッチ相手：ストアへ取り込み → 参照を統一
    const partners = (mData.results || []).map((r) => r.partner).filter(Boolean)
    profiles.ingestList(partners)
    matched.value = profiles.getMany(partners.map((p) => p.id))
    matchCount.value = mData?.count ?? matched.value.length

    // いいね受信：件数とトップ6
    likeCount.value = lData?.count ?? (lData.results?.length || 0)
    likesTop.value = (lData.results || []).slice(0, 6)
    profiles.ingestList(likesTop.value.map((x) => x.from_user).filter(Boolean))

    // いいね送信：件数とトップ6
    likesSentCount.value = lSentData?.count ?? (lSentData.results?.length || 0)
    likesSentTop.value = (lSentData.results || []).slice(0, 6)
    profiles.ingestList(likesSentTop.value.map((x) => x.to_user).filter(Boolean))

    // おすすめ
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
      <!-- 最上部：プロフィール進捗チェックリスト（UI_GUIDE §7.4） -->
      <ProfileChecklist
        :me="me"
        :fields="fields"
        :custom-values="customValues"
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
              <span>LCIQスコア</span>
            </span>
            <span class="mypage-metric-value tabular-nums">{{ lciqDisplay }}</span>
            <span class="mypage-metric-action">
              <span>診断・再診断</span>
              <IconChevronRight :size="14" :stroke-width="2" aria-hidden="true" />
            </span>
          </router-link>

          <router-link :to="{ name: 'liked' }" class="mypage-metric-item">
            <span class="mypage-metric-label">
              <IconHeart :size="14" :stroke-width="2" class="mypage-metric-icon--like" aria-hidden="true" />
              <span>もらったいいね</span>
            </span>
            <span class="mypage-metric-value tabular-nums">{{ likeCount }}</span>
            <span class="mypage-metric-action">
              <span>一覧を確認</span>
              <IconChevronRight :size="14" :stroke-width="2" aria-hidden="true" />
            </span>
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

      <!-- アクティビティタブ（マッチ / もらった / 送った） -->
      <section class="mypage-activity" aria-label="やり取り・いいね">
        <div class="mypage-tabs" role="tablist" aria-label="マイページタブ">
          <button
            id="tab-matched"
            type="button"
            role="tab"
            class="mypage-tab"
            :class="{ 'is-active': activeTab === 'matched' }"
            :aria-selected="activeTab === 'matched'"
            aria-controls="panel-matched"
            @click="activeTab = 'matched'"
          >
            <IconHeartHandshake :size="18" :stroke-width="1.75" aria-hidden="true" />
            <span>マッチ</span>
            <span v-if="matchCount" class="mypage-tab-count tabular-nums">{{ matchCount }}</span>
          </button>

          <button
            id="tab-likes"
            type="button"
            role="tab"
            class="mypage-tab"
            :class="{ 'is-active': activeTab === 'likes' }"
            :aria-selected="activeTab === 'likes'"
            aria-controls="panel-likes"
            @click="activeTab = 'likes'"
          >
            <IconHeart :size="18" :stroke-width="1.75" aria-hidden="true" />
            <span>もらった</span>
            <span v-if="likeCount" class="mypage-tab-count tabular-nums">{{ likeCount }}</span>
          </button>

          <button
            id="tab-likes-sent"
            type="button"
            role="tab"
            class="mypage-tab"
            :class="{ 'is-active': activeTab === 'likes-sent' }"
            :aria-selected="activeTab === 'likes-sent'"
            aria-controls="panel-likes-sent"
            @click="activeTab = 'likes-sent'"
          >
            <IconHeart :size="18" :stroke-width="1.75" aria-hidden="true" />
            <span>送った</span>
            <span v-if="likesSentCount" class="mypage-tab-count tabular-nums">{{ likesSentCount }}</span>
          </button>
        </div>

        <!-- タブ1：マッチ -->
        <div
          id="panel-matched"
          role="tabpanel"
          aria-labelledby="tab-matched"
          v-show="activeTab === 'matched'"
          class="mypage-tabpanel"
        >
          <template v-if="matched.length">
            <div class="mypage-user-grid">
              <UserCard
                v-for="u in matched"
                :key="u.id"
                :user="u"
                :viewer-me="me"
                :pfvs="[]"
                :matched="true"
                :placeholders="false"
                @message="router.push('/chats/' + u.id)"
                @open="router.push('/users/' + u.id)"
                @unlock="openUnlockSheet($event.feature)"
              />
            </div>
            <div class="mypage-more-row">
              <router-link to="/matches" class="mypage-more-link">
                <span>マッチ一覧を見る</span>
                <IconChevronRight :size="16" :stroke-width="2" aria-hidden="true" />
              </router-link>
            </div>
          </template>
          <StateFeedback
            v-else
            state="empty"
            variant="compact"
            title="まだマッチしたお相手はいません"
            message="気になるお相手にいいねを送って、出会いを見つけましょう。"
            action-label="お相手を探す"
            :icon="IconSearch"
            @action="router.push({ name: 'search' })"
          />
        </div>

        <!-- タブ2：もらったいいね -->
        <div
          id="panel-likes"
          role="tabpanel"
          aria-labelledby="tab-likes"
          v-show="activeTab === 'likes'"
          class="mypage-tabpanel"
        >
          <template v-if="likesTop.length">
            <div class="mypage-mini-grid">
              <UserCardMini
                v-for="like in likesTop"
                :key="like.id"
                :user="like.from_user"
                :viewer-me="me"
                :created-at="like.created_at"
                :link-to="`/users/${like.from_user?.id}`"
                @unlock="openUnlockSheet($event.feature)"
              />
            </div>
            <div class="mypage-more-row">
              <router-link to="/likes/received" class="mypage-more-link">
                <span>もらったいいね一覧を見る</span>
                <IconChevronRight :size="16" :stroke-width="2" aria-hidden="true" />
              </router-link>
            </div>
          </template>
          <StateFeedback
            v-else
            state="empty"
            variant="compact"
            title="まだもらったいいねはありません"
            message="プロフィールを充実させると、お相手からいいねが届きやすくなります。"
            action-label="お相手を探す"
            :icon="IconHeart"
            @action="router.push({ name: 'search' })"
          />
        </div>

        <!-- タブ3：送ったいいね -->
        <div
          id="panel-likes-sent"
          role="tabpanel"
          aria-labelledby="tab-likes-sent"
          v-show="activeTab === 'likes-sent'"
          class="mypage-tabpanel"
        >
          <template v-if="likesSentTop.length">
            <div class="mypage-mini-grid">
              <UserCardMini
                v-for="like in likesSentTop"
                :key="like.id"
                :user="like.to_user"
                :viewer-me="me"
                :created-at="like.created_at"
                :link-to="`/users/${like.to_user?.id}`"
                @unlock="openUnlockSheet($event.feature)"
              />
            </div>
            <div class="mypage-more-row">
              <router-link to="/likes/sent" class="mypage-more-link">
                <span>送ったいいね一覧を見る</span>
                <IconChevronRight :size="16" :stroke-width="2" aria-hidden="true" />
              </router-link>
            </div>
          </template>
          <StateFeedback
            v-else
            state="empty"
            variant="compact"
            title="まだいいねを送っていません"
            message="気になるお相手を見つけて、気軽にいいねを送ってみましょう。"
            action-label="お相手を探す"
            :icon="IconSearch"
            @action="router.push({ name: 'search' })"
          />
        </div>
      </section>

      <!-- 各種情報・メニューリスト -->
      <section class="mypage-menu-group" aria-label="アカウント・メニュー">
        <ul class="mypage-menu-list">
          <!-- アコーディオン1：あなたのプロフィール -->
          <li class="mypage-menu-li">
            <button
              type="button"
              class="mypage-menu-row"
              :aria-expanded="profileExpanded"
              aria-controls="mypage-profile-panel"
              @click="profileExpanded = !profileExpanded"
            >
              <IconUser :size="20" :stroke-width="1.75" class="mypage-menu-icon" aria-hidden="true" />
              <span class="mypage-menu-label">あなたのプロフィール</span>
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

          <!-- アコーディオン2：ユーザー・プラン情報 -->
          <li class="mypage-menu-li">
            <button
              type="button"
              class="mypage-menu-row"
              :aria-expanded="planExpanded"
              aria-controls="mypage-plan-panel"
              @click="planExpanded = !planExpanded"
            >
              <IconCrown :size="20" :stroke-width="1.75" class="mypage-menu-icon" aria-hidden="true" />
              <span class="mypage-menu-label">ご契約・プラン情報</span>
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
            <router-link to="/footprints" class="mypage-menu-row">
              <IconPaw :size="20" :stroke-width="1.75" class="mypage-menu-icon" aria-hidden="true" />
              <span class="mypage-menu-label">あしあと</span>
              <IconChevronRight :size="18" :stroke-width="1.75" class="mypage-menu-chevron" aria-hidden="true" />
            </router-link>
          </li>

          <li class="mypage-menu-li">
            <router-link to="/matches" class="mypage-menu-row">
              <IconUsers :size="20" :stroke-width="1.75" class="mypage-menu-icon" aria-hidden="true" />
              <span class="mypage-menu-label">マッチ一覧</span>
              <IconChevronRight :size="18" :stroke-width="1.75" class="mypage-menu-chevron" aria-hidden="true" />
            </router-link>
          </li>

          <li class="mypage-menu-li">
            <router-link to="/likes/sent" class="mypage-menu-row">
              <IconHeart :size="20" :stroke-width="1.75" class="mypage-menu-icon" aria-hidden="true" />
              <span class="mypage-menu-label">送ったいいね</span>
              <IconChevronRight :size="18" :stroke-width="1.75" class="mypage-menu-chevron" aria-hidden="true" />
            </router-link>
          </li>

          <li class="mypage-menu-li">
            <router-link to="/chats" class="mypage-menu-row">
              <IconMail :size="20" :stroke-width="1.75" class="mypage-menu-icon" aria-hidden="true" />
              <span class="mypage-menu-label">メッセージ</span>
              <IconChevronRight :size="18" :stroke-width="1.75" class="mypage-menu-chevron" aria-hidden="true" />
            </router-link>
          </li>

          <li class="mypage-menu-li">
            <router-link :to="{ name: 'plan-checkout' }" class="mypage-menu-row">
              <IconChartBar :size="20" :stroke-width="1.75" class="mypage-menu-icon" aria-hidden="true" />
              <span class="mypage-menu-label">プラン購入・アップグレード</span>
              <IconChevronRight :size="18" :stroke-width="1.75" class="mypage-menu-chevron" aria-hidden="true" />
            </router-link>
          </li>

          <li class="mypage-menu-li">
            <router-link to="/blocks" class="mypage-menu-row">
              <IconBan :size="20" :stroke-width="1.75" class="mypage-menu-icon" aria-hidden="true" />
              <span class="mypage-menu-label">ブロックした相手</span>
              <IconChevronRight :size="18" :stroke-width="1.75" class="mypage-menu-chevron" aria-hidden="true" />
            </router-link>
          </li>

          <li class="mypage-menu-li">
            <router-link to="/contact" class="mypage-menu-row">
              <IconHelpCircle :size="20" :stroke-width="1.75" class="mypage-menu-icon" aria-hidden="true" />
              <span class="mypage-menu-label">お問い合わせ</span>
              <IconChevronRight :size="18" :stroke-width="1.75" class="mypage-menu-chevron" aria-hidden="true" />
            </router-link>
          </li>
        </ul>
      </section>
    </template>

    <!-- 段階的機能解放シート -->
    <UnlockSheet
      v-model="unlockSheetOpen"
      :me="me"
      :feature="unlockFeature"
    />
  </div>
</template>
