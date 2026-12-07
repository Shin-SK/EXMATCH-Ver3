<!-- src/views/PlanCheckout.vue -->
<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  IconAlertCircle,
  IconCheck,
  IconChevronDown,
  IconChevronLeft,
  IconCircleCheckFilled,
  IconExternalLink,
  IconGift,
  IconLoader2,
  IconLock,
  IconShieldCheck,
  IconSparkles,
} from '@tabler/icons-vue'
import { createCheckout, fetchCheckoutOffer } from '@/api'
import StateFeedback from '@/components/StateFeedback.vue'
import { salesDisclosureUrl, termsUrl } from '@/legalLinks'

const router = useRouter()

// ネイティブアプリ（Capacitor）実行時はストア審査ルールに従い Web お得訴求を非表示にする
const isNativeApp = Boolean(typeof window !== 'undefined' && window.Capacitor?.isNativePlatform?.())

const offer = ref(null)
const loadingOffer = ref(true)
const offerError = ref('')

async function loadOffer() {
  loadingOffer.value = true
  offerError.value = ''
  try {
    offer.value = await fetchCheckoutOffer()
  } catch {
    offerError.value = '現在の購入条件を読み込めませんでした。通信環境をご確認のうえ再試行してください。'
  } finally {
    loadingOffer.value = false
  }
}

onMounted(loadOffer)

// —— 標準プラン ——
const basePrice = 4500 // 1ヶ月の月額（比較基準）

const plans = [
  {
    key: 'standard_3m',
    title: '3ヶ月パック',
    months: 3,
    perMonth: 3850,
    total: 11550,
    discount: 14,
  },
  {
    key: 'standard_6m',
    title: '6ヶ月パック',
    months: 6,
    perMonth: 3150,
    total: 18900,
    discount: 30,
    recommended: true,
  },
  {
    key: 'standard_12m',
    title: '12ヶ月パック',
    months: 12,
    perMonth: 2450,
    total: 29400,
    discount: 46,
  },
]

const single = {
  key: 'standard_1m',
  title: '1ヶ月パック',
  months: 1,
  perMonth: 4500,
  total: 4500,
}

const allPlans = [...plans, single]

const selectedPlan = ref('')

// —— 追加オプション（プラスプロフィール）——
const optionMonthlyPrice = computed(() => (offer.value?.option_discount ? 750 : 1500))

const plusOptions = computed(() =>
  [
    { key: 'plus_1m', label: '1ヶ月', months: 1 },
    { key: 'plus_3m', label: '3ヶ月', months: 3 },
    { key: 'plus_6m', label: '6ヶ月', months: 6 },
    { key: 'plus_12m', label: '12ヶ月', months: 12 },
  ].map((option) => ({
    ...option,
    total: option.months * optionMonthlyPrice.value,
  })),
)

const selectedPlus = ref('')
const plusEnabled = computed(() => Boolean(selectedPlus.value))

// —— 計算 ——
const selectedPlanData = computed(() => {
  if (!selectedPlan.value) return null
  return allPlans.find((p) => p.key === selectedPlan.value) || null
})

const selectedPlusData = computed(() => {
  if (!selectedPlus.value) return null
  return plusOptions.value.find((o) => o.key === selectedPlus.value) || null
})

const selectedBonusMonths = computed(() => {
  if (!selectedPlan.value) return 0
  return offer.value?.bonus_months?.[selectedPlan.value] || 0
})

const orderTotal = computed(() => {
  let t = 0
  if (selectedPlanData.value) t += selectedPlanData.value.total
  if (selectedPlusData.value) t += selectedPlusData.value.total
  return t
})

const canSubmit = computed(() => Boolean(offer.value && selectedPlan.value))
const submitting = ref(false)
const err = ref('')

const freeFeatures = [
  '価値観診断（LCIQ）',
  '価値観マッチ（相性によるご紹介）',
  'お相手のプロフィール閲覧',
  'お相手への「いいね！」送信',
  '「いいね！」をくれた方とのマッチング（無制限）',
  '非表示機能',
  'マッチ成立・本人確認後の初回メッセージ1通',
]

function formatPrice(n) {
  return Number(n || 0).toLocaleString()
}

function togglePlusSwitch() {
  if (plusEnabled.value) {
    selectedPlus.value = ''
    return
  }
  const matchedMonths = selectedPlanData.value?.months
  const matchedKey = matchedMonths ? `plus_${matchedMonths}m` : 'plus_1m'
  const exists = plusOptions.value.some((o) => o.key === matchedKey)
  selectedPlus.value = exists ? matchedKey : 'plus_1m'
}

function selectPlusPeriod(key) {
  selectedPlus.value = key
}

function goBack() {
  if (window.history.length > 1) {
    router.back()
  } else {
    router.push({ name: 'mypage' })
  }
}

async function submitCheckout() {
  if (!canSubmit.value || submitting.value) return
  submitting.value = true
  err.value = ''
  try {
    const options = selectedPlus.value ? [selectedPlus.value] : []
    const payload = {
      plan: selectedPlan.value,
      options,
      offer_version: offer.value.version,
    }
    const res = await createCheckout(payload)
    const url = res?.url || res?.redirect_url
    if (url) {
      window.location.href = url
      return
    }
    err.value = '購入画面を開けませんでした。時間をおいてお試しください。'
  } catch (e) {
    if (e?.response?.status === 409) {
      offer.value = null
      await loadOffer()
      err.value = '購入条件が変更されました。内容を確認してから、もう一度お進みください。'
      return
    }
    err.value = e?.response?.status === 503
      ? '現在、お支払いはご利用いただけません。'
      : '購入画面を開けませんでした。時間をおいてお試しください。'
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div class="plan-page">
    <!-- スティッキーヘッダー -->
    <header class="plan-topbar">
      <button type="button" class="plan-topbar__back" aria-label="戻る" @click="goBack">
        <IconChevronLeft :size="22" :stroke-width="2" aria-hidden="true" />
      </button>
      <h1 class="plan-topbar__title">プラン・お支払い</h1>
      <span class="plan-topbar__spacer" aria-hidden="true" />
    </header>

    <div class="plan-body">
      <div class="plan-intro">
        <p class="plan-intro__lead">
          スタンダードプランでは、本人確認後にマッチしたお相手と継続してメッセージをやり取りできます。
        </p>
      </div>

      <aside v-if="!isNativeApp" class="plan-web-perk" aria-label="Web限定価格のご案内">
        <div class="plan-web-perk__head">
          <span class="plan-web-perk__badge">
            <IconSparkles :size="13" :stroke-width="2" aria-hidden="true" />
            <span>Web限定価格</span>
          </span>
          <strong class="plan-web-perk__title">Webからのご契約がいちばんお得です</strong>
        </div>
        <p class="plan-web-perk__desc">
          クレジットカード決済で手数料の上乗せなし。今後リリース予定のアプリ版でも同じアカウントのままご利用いただけます。
        </p>
      </aside>

      <StateFeedback
        v-if="offerError"
        state="error"
        variant="compact"
        title="購入条件を読み込めませんでした"
        :message="offerError"
        action-label="もう一度読み込む"
        @retry="loadOffer"
      />

      <form class="plan-form" @submit.prevent="submitCheckout">
        <!-- スタンダードプラン -->
        <section class="plan-section" aria-labelledby="standard-plan-heading">
          <div class="plan-section__head">
            <h2 id="standard-plan-heading" class="plan-section__title">スタンダードプラン</h2>
            <span class="plan-section__sub">税込・一括払い</span>
          </div>

          <div class="plan-cards" role="radiogroup" aria-label="スタンダードプラン一覧">
            <label
              v-for="p in allPlans"
              :key="p.key"
              class="plan-card"
              :class="{
                'is-selected': selectedPlan === p.key,
                'is-recommended': Boolean(p.recommended),
              }"
            >
              <input
                v-model="selectedPlan"
                type="radio"
                name="plan"
                class="plan-card__radio"
                :value="p.key"
                :aria-label="p.title"
              />

              <div class="plan-card__top">
                <div class="plan-card__title-wrap">
                  <span class="plan-card__indicator" aria-hidden="true">
                    <IconCircleCheckFilled v-if="selectedPlan === p.key" :size="22" />
                    <span v-else class="plan-card__indicator-empty" />
                  </span>
                  <span class="plan-card__title">{{ p.title }}</span>
                </div>

                <div class="plan-card__badges">
                  <span v-if="p.recommended" class="plan-badge plan-badge--primary">おすすめ</span>
                  <span v-if="p.discount" class="plan-badge plan-badge--soft tabular-nums">
                    {{ p.discount }}% OFF
                  </span>
                </div>
              </div>

              <div class="plan-card__pricing">
                <div class="plan-card__meta">
                  <span class="plan-card__total tabular-nums">
                    合計 {{ formatPrice(p.total) }}円
                  </span>
                  <span v-if="p.discount" class="plan-card__savings tabular-nums">
                    1ヶ月プランより月{{ formatPrice(basePrice - p.perMonth) }}円おトク
                  </span>
                  <span v-else class="plan-card__savings">
                    まずは1ヶ月から試したい方向け
                  </span>
                </div>

                <div class="plan-card__monthly">
                  <s v-if="p.discount" class="plan-card__orig tabular-nums">
                    {{ formatPrice(basePrice) }}円/月
                  </s>
                  <div class="plan-card__per-month tabular-nums">
                    <span class="plan-card__amount">{{ formatPrice(p.perMonth) }}</span>
                    <span class="plan-card__unit">円/月</span>
                  </div>
                </div>
              </div>

              <div v-if="offer?.bonus_months?.[p.key]" class="plan-card__bonus">
                <IconGift :size="16" :stroke-width="1.75" aria-hidden="true" />
                <span class="tabular-nums">
                  オープニング特典：{{ offer.bonus_months[p.key] }}ヶ月分プレゼント
                </span>
              </div>
            </label>
          </div>
        </section>

        <!-- 追加オプション：プラスプロフィール（iOS風トグル＋期間選択） -->
        <section id="option" class="plan-section" aria-labelledby="plus-option-heading">
          <div class="plan-section__head">
            <h2 id="plus-option-heading" class="plan-section__title">追加オプション</h2>
            <span class="plan-badge plan-badge--neutral">任意</span>
          </div>

          <div class="plan-option-card" :class="{ 'is-enabled': plusEnabled }">
            <button
              type="button"
              role="switch"
              class="plan-switch-row"
              :aria-checked="plusEnabled"
              :disabled="!offer"
              @click="togglePlusSwitch"
            >
              <span class="plan-option-card__icon" aria-hidden="true">
                <IconSparkles :size="20" :stroke-width="1.75" />
              </span>

              <span class="plan-switch-row__body">
                <span class="plan-switch-row__title-line">
                  <span class="plan-switch-row__title">プラスプロフィール</span>
                  <span v-if="offer?.option_discount" class="plan-badge plan-badge--soft tabular-nums">
                    50% OFF
                  </span>
                </span>
                <span v-if="offer" class="plan-switch-row__price tabular-nums">
                  <s v-if="offer.option_discount" class="plan-option-price__orig">1,500円/月</s>
                  <span>{{ formatPrice(optionMonthlyPrice) }}円/月</span>
                </span>
              </span>

              <span class="plan-toggle" :class="{ 'is-on': plusEnabled }" aria-hidden="true">
                <span class="plan-toggle__thumb" />
              </span>
            </button>

            <p class="plan-option-card__desc">
              本人確認済みでマッチし、公開を許可したお相手の結婚観・ライフスタイル・価値観の詳細プロフィールを閲覧できます。
            </p>

            <div
              v-if="offer && plusEnabled"
              class="plan-option-periods"
            >
              <p class="plan-option-periods__label">オプション期間を選択</p>
              <div class="plan-option-grid" role="radiogroup" aria-label="プラスプロフィール期間選択">
                <button
                  v-for="opt in plusOptions"
                  :key="opt.key"
                  type="button"
                  role="radio"
                  class="plan-option-btn"
                  :class="{ 'is-active': selectedPlus === opt.key }"
                  :aria-label="`プラスプロフィール ${opt.label}`"
                  :aria-checked="selectedPlus === opt.key"
                  @click="selectPlusPeriod(opt.key)"
                >
                  <span class="plan-option-btn__top">
                    <span class="plan-option-btn__label">{{ opt.label }}</span>
                    <IconCheck v-if="selectedPlus === opt.key" :size="15" :stroke-width="2.5" aria-hidden="true" />
                  </span>
                  <span class="plan-option-btn__price tabular-nums">{{ formatPrice(opt.total) }}円</span>
                </button>
              </div>
            </div>

            <p class="plan-option-hint">
              ※ オプションのみの購入はできません。スタンダードプランと合わせてお選びください。
            </p>
          </div>
        </section>

        <!-- ご注文内容サマリー -->
        <section v-if="selectedPlanData" class="plan-summary" aria-labelledby="order-summary-heading">
          <h2 id="order-summary-heading" class="plan-summary__title">ご注文内容の確認</h2>

          <dl class="plan-summary__list">
            <div class="plan-summary__row">
              <dt>{{ selectedPlanData.title }}</dt>
              <dd class="tabular-nums">¥{{ formatPrice(selectedPlanData.total) }}</dd>
            </div>

            <div v-if="selectedBonusMonths > 0" class="plan-summary__row plan-summary__row--bonus">
              <dt>キャンペーン特典</dt>
              <dd class="tabular-nums">+{{ selectedBonusMonths }}ヶ月分</dd>
            </div>

            <div v-if="selectedPlusData" class="plan-summary__row">
              <dt>プラスプロフィール（{{ selectedPlusData.label }}）</dt>
              <dd class="tabular-nums">¥{{ formatPrice(selectedPlusData.total) }}</dd>
            </div>
          </dl>

          <div class="plan-summary__total">
            <span>合計（税込）</span>
            <span class="plan-summary__total-amount tabular-nums">¥{{ formatPrice(orderTotal) }}</span>
          </div>
        </section>

        <!-- 決済前の安心注記（自動更新なし・男女共通・特商法/規約リンク） -->
        <section class="plan-reassurance" aria-label="ご利用・お支払いに関する安心案内">
          <div class="plan-reassurance__head">
            <IconShieldCheck :size="18" :stroke-width="1.75" class="plan-reassurance__icon" aria-hidden="true" />
            <h2 class="plan-reassurance__title">安心の明朗会計・自動更新なし</h2>
          </div>
          <ul class="plan-reassurance__list">
            <li>
              <IconCheck :size="15" :stroke-width="2.2" aria-hidden="true" />
              <span><strong>自動更新なし（一括買い切り）</strong>：期間終了後は自動でフリープラン（0円）へ移行します。</span>
            </li>
            <li>
              <IconCheck :size="15" :stroke-width="2.2" aria-hidden="true" />
              <span><strong>成婚料・ポイント課金 0円</strong>：表示金額以外の追加費用はかかりません。</span>
            </li>
            <li>
              <IconCheck :size="15" :stroke-width="2.2" aria-hidden="true" />
              <span><strong>男女共通料金</strong>：真剣に結婚を考える方同士の出会いのため、男女同額です。</span>
            </li>
          </ul>
          <div v-if="salesDisclosureUrl || termsUrl" class="plan-reassurance__links">
            <a
              v-if="salesDisclosureUrl"
              :href="salesDisclosureUrl"
              target="_blank"
              rel="noopener noreferrer"
              class="plan-reassurance__link"
            >
              <span>特定商取引法に基づく表記</span>
              <IconExternalLink :size="13" :stroke-width="1.75" aria-hidden="true" />
            </a>
            <a
              v-if="termsUrl"
              :href="termsUrl"
              target="_blank"
              rel="noopener noreferrer"
              class="plan-reassurance__link"
            >
              <span>利用規約</span>
              <IconExternalLink :size="13" :stroke-width="1.75" aria-hidden="true" />
            </a>
          </div>
        </section>

        <!-- 決済アクション -->
        <div class="plan-checkout-action">
          <div v-if="err" class="plan-error-banner" role="alert">
            <IconAlertCircle :size="18" :stroke-width="1.75" class="plan-error-banner__icon" aria-hidden="true" />
            <span>{{ err }}</span>
          </div>

          <button
            type="submit"
            class="plan-submit-btn"
            :disabled="!canSubmit || submitting"
            :aria-busy="submitting"
          >
            <IconLoader2
              v-if="submitting || loadingOffer"
              :size="18"
              :stroke-width="2"
              class="plan-spin"
              aria-hidden="true"
            />
            <span>
              {{
                submitting
                  ? '決済画面を準備中…'
                  : !offer
                    ? '購入条件を確認中'
                    : canSubmit
                      ? `¥${formatPrice(orderTotal)} でお支払いへ進む`
                      : 'プランを選択してください'
              }}
            </span>
          </button>

          <p class="plan-security-note">
            <IconLock :size="14" :stroke-width="1.75" aria-hidden="true" />
            <span>安全な決済画面（Stripe）へ移動します</span>
          </p>
        </div>

        <!-- フリープランとの比較 -->
        <details class="plan-compare">
          <summary class="plan-compare__summary">
            <span>フリープラン（0円）で使える機能を見る</span>
            <IconChevronDown :size="18" :stroke-width="1.75" class="plan-compare__chevron" aria-hidden="true" />
          </summary>
          <div class="plan-compare__body">
            <ul class="plan-feature-list">
              <li v-for="item in freeFeatures" :key="item">
                <IconCheck :size="16" :stroke-width="2" aria-hidden="true" />
                <span>{{ item }}</span>
              </li>
            </ul>
            <p class="plan-compare__note">
              ※ フリープランでは上記機能のみご利用いただけます（0円/月）
            </p>
          </div>
        </details>
      </form>
    </div>
  </div>
</template>
