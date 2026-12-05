<script setup>
import { ref, computed, onMounted } from 'vue'
import { createCheckout, fetchCheckoutOffer } from '@/api'
import { IconChevronsDown, IconCheck } from '@tabler/icons-vue'

const offer = ref(null)
const offerError = ref('')

async function loadOffer() {
  offerError.value = ''
  try {
    offer.value = await fetchCheckoutOffer()
  } catch {
    offerError.value = '現在の購入条件を読み込めませんでした。'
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
    discount: 14
  },
  {
    key: 'standard_6m',
    title: '6ヶ月パック',
    months: 6,
    perMonth: 3150,
    total: 18900,
    discount: 30,
    recommended: true
  },
  {
    key: 'standard_12m',
    title: '12ヶ月パック',
    months: 12,
    perMonth: 2450,
    total: 29400,
    discount: 46
  },
]
const single = { key: 'standard_1m', title: '1ヶ月パック', months: 1, perMonth: 4500, total: 4500 }

const selectedPlan = ref('')

// —— 追加オプション（プラスプロフィール）——
const plusOptions = computed(() => [
  { key: 'plus_1m', label: '1ヶ月', months: 1 },
  { key: 'plus_3m', label: '3ヶ月', months: 3 },
  { key: 'plus_6m', label: '6ヶ月', months: 6 },
  { key: 'plus_12m', label: '12ヶ月', months: 12 },
].map(option => ({ ...option, total: option.months * optionMonthlyPrice.value })))
const optionMonthlyPrice = computed(() => offer.value?.option_discount ? 750 : 1500)
const selectedPlus = ref('')

// —— 計算 ——
const selectedPlanData = computed(() => {
  if (!selectedPlan.value) return null
  if (selectedPlan.value === single.key) return single
  return plans.find(p => p.key === selectedPlan.value)
})

const selectedPlusData = computed(() => {
  if (!selectedPlus.value) return null
  return plusOptions.value.find(o => o.key === selectedPlus.value)
})

const orderTotal = computed(() => {
  let t = 0
  if (selectedPlanData.value) t += selectedPlanData.value.total
  if (selectedPlusData.value) t += selectedPlusData.value.total
  return t
})

const canSubmit = computed(() => !!offer.value && !!selectedPlan.value)
const submitting = ref(false)
const err = ref('')

function formatPrice(n) {
  return n.toLocaleString()
}

async function submitCheckout() {
  if (!canSubmit.value || submitting.value) return
  submitting.value = true
  err.value = ''
  try {
    const options = selectedPlus.value ? [selectedPlus.value] : []
    const payload = { plan: selectedPlan.value, options, offer_version: offer.value.version }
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
  <div class="upgrade-plan">
    <!-- 見出し -->
    <div class="head-set">
      <h2>PLAN</h2>
      <h3>プラン購入</h3>
    </div>

    <form @submit.prevent="submitCheckout">
      <!-- Standard plan -->
      <div class="standard">
        <p class="lead">スタンダードプランでは<br>本人確認後にメッセージを続けられます</p>

        <div class="standard__wrap">
          <!-- 複数パック -->
          <div
            v-for="p in plans"
            :key="p.key"
            class="box"
            :class="{ selected: selectedPlan === p.key, recommended: p.recommended }"
            @click="selectedPlan = p.key"
          >
            <div class="badge-recommend" v-if="p.recommended">おすすめ</div>
            <div class="badge-discount">{{ p.discount }}%OFF</div>

            <div class="price">
              <div class="head">{{ p.title }}</div>
              <div class="inner">
                <div class="wrap">
                  <div class="original-price">
                    <s>{{ formatPrice(basePrice) }}円/月</s>
                  </div>
                  <div class="numb">
                    {{ formatPrice(p.perMonth) }}<small>円/月</small>
                  </div>
                  <div class="savings">
                    1ヶ月プランより<strong>{{ formatPrice(basePrice - p.perMonth) }}円/月</strong>おトク
                  </div>
                </div>
              </div>

              <div class="amount">
                <span>合計</span>{{ formatPrice(p.total) }}円
              </div>
            </div>

            <div v-if="offer?.bonus_months?.[p.key]" class="special">
              <div class="item opening">
                <div class="head">オープニングキャンペーン</div>
                <div class="text">{{ offer.bonus_months[p.key] }}ヶ月分<br>プレゼント</div>
              </div>
            </div>

            <label class="select-btn" :class="{ active: selectedPlan === p.key }">
              <input
                type="radio"
                name="plan"
                :value="p.key"
                :aria-label="p.title"
                v-model="selectedPlan"
              />
              <IconCheck v-if="selectedPlan === p.key" :size="16" />
              {{ selectedPlan === p.key ? '選択中' : '選択する' }}
            </label>
          </div>
        </div>

        <!-- 1ヶ月パック -->
        <div class="single" :class="{ selected: selectedPlan === single.key }" @click="selectedPlan = single.key">
          <div class="head">{{ single.title }}</div>
          <div class="price">
            <div class="numb">{{ formatPrice(single.perMonth) }}<span>円/月</span></div>
            <label :class="{ active: selectedPlan === single.key }">
              <input
                type="radio"
                name="plan"
                :value="single.key"
                :aria-label="single.title"
                v-model="selectedPlan"
              />
              <IconCheck v-if="selectedPlan === single.key" :size="16" />
              {{ selectedPlan === single.key ? '選択中' : '選択する' }}
            </label>
          </div>
        </div>
      </div>

      <!-- Option: Plus Profile -->
      <div class="option" id="option">
        <div class="head-set">
          <h2>PLUS PROFILE</h2>
          <h3>追加オプション</h3>
        </div>
        <p class="small text-muted">本人確認済みでマッチが成立し、公開を許可したお相手のプラスプロフィールを閲覧できます。</p>

        <p class="text-center my-4">ご要望にお答えして<br>深い部分までわかる追加オプションを導入しました</p>

        <div class="wrap">
          <!-- 左: 価格カード（割引表示） -->
          <div v-if="offer" class="price special">
            <div v-if="offer.option_discount" class="normal">
              <div class="numb">
                1,500<span>円/月</span>
              </div>
            </div>
            <div v-if="offer.option_discount" class="arrow">
              <IconChevronsDown />
            </div>
            <div class="down">
              <div v-if="offer.option_discount" class="off">50%<br>OFF</div>
              <div class="numb">{{ formatPrice(optionMonthlyPrice) }}<span>円/月</span></div>
            </div>
          </div>

          <!-- 右: 説明 -->
          <ul>
            <li>性指向がわかる</li>
          </ul>
        </div>

        <!-- カート（トグル選択） -->
        <div v-if="offer" class="cart">
          <div class="items">
            <div
              v-for="opt in plusOptions"
              :key="opt.key"
              class="item"
              :class="{ active: selectedPlus === opt.key }"
              @click="selectedPlus = selectedPlus === opt.key ? '' : opt.key"
            >
              <div class="item-content">
                <span class="item-label">{{ opt.label }}</span>
                <span class="item-price">{{ formatPrice(opt.total) }}円</span>
              </div>
              <button
                type="button"
                class="select-btn plus"
                :class="{ active: selectedPlus === opt.key }"
                :aria-label="`プラスプロフィール ${opt.label}`"
                :aria-pressed="selectedPlus === opt.key"
                @click.stop="selectedPlus = selectedPlus === opt.key ? '' : opt.key"
              >
                <IconCheck v-if="selectedPlus === opt.key" :size="14" />
                {{ selectedPlus === opt.key ? '選択中' : '選択する' }}
              </button>
            </div>
          </div>
          <p class="cart-hint">※ オプションのみの購入はできません。プランと合わせてお選びください。</p>
        </div>
      </div>

      <!-- 注文サマリー -->
      <div class="order-summary" v-if="selectedPlan">
        <h4>ご注文内容</h4>
        <div class="summary-row">
          <span>{{ selectedPlanData?.title }}</span>
          <span>¥{{ formatPrice(selectedPlanData?.total || 0) }}</span>
        </div>
        <div class="summary-row" v-if="selectedPlusData">
          <span>プラスプロフィール {{ selectedPlusData.label }}</span>
          <span>¥{{ formatPrice(selectedPlusData.total) }}</span>
        </div>
        <div class="summary-total">
          <span>合計（税込）</span>
          <span>¥{{ formatPrice(orderTotal) }}</span>
        </div>
      </div>

      <!-- 決済ボタン（1つだけ） -->
      <div class="checkout-action">
        <div v-if="offerError" role="alert" class="mb-2">
          <p>{{ offerError }}</p>
          <button type="button" class="btn btn-outline-primary" @click="loadOffer">もう一度読み込む</button>
        </div>
        <button class="btn btn-primary w-100" type="submit" :disabled="!canSubmit || submitting">
          {{ submitting ? '処理中…' : !offer ? '購入条件を確認中' : canSubmit ? `${selectedPlanData?.title}で購入に進む` : 'プランを選択してください' }}
        </button>
        <p v-if="err" role="alert" class="error">{{ err }}</p>
      </div>

      <!-- 無料プランとの比較（折りたたみ） -->
      <details class="free-compare">
        <summary>フリープランとの比較を見る</summary>
        <div class="free-compare__body">
          <ul>
            <li>価値観診断</li>
            <li>価値観マッチ ( 価値観による紹介 )</li>
            <li>お相手のプロフィールを見る</li>
            <li>お相手に「いいね！」をする</li>
            <li>「いいね！」をくれた方とマッチングする ( 無制限 )</li>
            <li>非表示機能</li>
            <li>マッチ成立・本人確認後に初回メッセージ1通</li>
          </ul>
          <p class="free-note">※ フリープランでは上記機能のみご利用いただけます（0円/月）</p>
        </div>
      </details>
    </form>
  </div>
</template>

<style scoped>
.object-fit-contain{ object-fit:contain }

.select-btn {
  position: relative;
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 4px;
  width: 100%;
  margin-top: 16px;
  padding: 8px 4px;
  background-color: #fff;
  border: 1px solid #004C71;
  border-radius: 100px;
  color: #004C71;
  font-size: 1rem;
  cursor: pointer;
  transition: background 0.2s, color 0.2s;
}
.select-btn input {
  position: absolute;
  opacity: 0;
}
.select-btn.active,
.select-btn:has(> input:checked) {
  background: #004C71;
  color: #fff;
}
.select-btn.plus {
  margin-top: 8px;
  padding: 6px 4px;
  font-size: 0.875rem;
}
.item.active .select-btn.plus,
.item.active .select-btn.plus.active {
  background: #fff;
  color: #004C71;
  border-color: #fff;
}
</style>
