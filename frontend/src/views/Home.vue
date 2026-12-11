<!-- src/views/Home.vue -->
<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import {
  IconCheck,
  IconChevronDown,
  IconChevronRight,
  IconExternalLink,
  IconHeart,
  IconHeadset,
  IconLock,
  IconMenu2,
  IconReceipt,
  IconShieldCheck,
  IconSparkles,
  IconUserCheck,
} from '@tabler/icons-vue'
import { fetchCheckoutOffer } from '@/api'
import { termsUrl, privacyUrl, salesDisclosureUrl } from '@/legalLinks'
import BottomSheet from '@/components/BottomSheet.vue'

const route = useRoute()
const offer = ref(null)
const navOpen = ref(false)
const openFaq = ref(0)

const loginHref = computed(() => {
  const n = route.query.next
  const next = Array.isArray(n) ? n[0] : (n || '')
  return next ? `/login?next=${encodeURIComponent(next)}` : '/login'
})

// サンプル会員プレビュー切替
const currentLoop = ref('female')
function setLoop(gender) {
  currentLoop.value = gender
}

function buildSamples(count, gender = 'female') {
  const suffix = gender === 'male' ? '-m' : ''
  return Array.from({ length: count }, (_, i) => {
    const n = i + 1
    return {
      id: `${gender}-${n}`,
      img: `/img/smp${n}${suffix}.webp`,
    }
  })
}

const femaleProfiles = buildSamples(10, 'female')
const maleProfiles = buildSamples(10, 'male')
const visibleProfiles = computed(() =>
  currentLoop.value === 'female' ? femaleProfiles : maleProfiles
)

const FEATURES = [
  {
    eyebrow: 'EXMATCHが本気な理由 1',
    title: '恋愛偏差値®（LCIQ）で相性を可視化',
    img: '/img/honki-1.webp',
    text: 'LCIQ®による6つの恋愛力をもとに、価値観の合うお相手と出会いやすくします。自分の恋愛傾向を知ることで、関係づくりにも役立ちます。',
  },
  {
    eyebrow: '成長サポート',
    title: 'トライサポートで恋愛力を高める',
    img: '/img/honki-2.webp',
    text: '今のスコアが低くても大丈夫。EXMarry運営の「トライサポート」で学びながら何度でも再診断できます。',
  },
  {
    eyebrow: 'EXMATCHが本気な理由 2',
    title: 'プラスプロフィールで深い価値観を共有',
    img: '/img/honki-3.webp',
    text: '本人確認済み・マッチ成立・相互同意という安心の条件のもと、交際前に大切な価値観をすり合わせることができます。',
  },
  {
    eyebrow: '誠実な出会い',
    title: '飾らない自分でパートナーと出会う',
    img: '/img/honki-4.webp',
    text: '約30秒の無料登録ですぐにお相手を探せます。プロフィール充実や本人確認・独身証明を進めることでトークが解放され、信頼リングも育ちます。',
  },
]

const VOICES = [
  {
    img: '/img/koe-1.webp',
    title: '頑張ったから出会いがあった',
    body: '最初は少し手間に感じることもありましたが、真剣な方が多い分、安心して向き合えました。今では始めて本当によかったと思っています。',
  },
  {
    img: '/img/koe-2.webp',
    title: '本気で出会いたい人にぴったり',
    body: '最初は恋愛偏差値が低かったのですが、トライサポートで学びながら改善でき、価値観の合うお相手と出会うことができました。',
  },
  {
    img: '/img/koe-3.webp',
    title: '適当な人がいない安心感',
    body: '友達探しではなく結婚を前提に考えていた私にはぴったりでした。相性の目安が見えるので、会話も自然に進みました。',
  },
]

const FREE_FEATURES = [
  '価値観診断・価値観マッチ（おすすめ紹介）',
  'お相手のプロフィール検索・閲覧',
  '「いいね！」送信・マッチング成立（無制限）',
  'ブロック・非表示・通報などの安全機能',
  'マッチ成立・本人確認後に初回メッセージ1通',
]

const PACKS = [
  { key: 'standard_3m', label: '3ヶ月パック', monthly: '3,850', total: '11,550' },
  { key: 'standard_6m', label: '6ヶ月パック', monthly: '3,150', total: '18,900' },
  { key: 'standard_12m', label: '12ヶ月パック', monthly: '2,450', total: '29,400' },
]

const SECURITY_ITEMS = [
  {
    icon: IconLock,
    title: 'プライバシー保護',
    desc: '本人確認書類は非公開管理。一般会員に表示されません。',
  },
  {
    icon: IconUserCheck,
    title: '本人確認・信頼ランク',
    desc: '身分証明書の承認後にトークを解放。独身証明まで完了するとゴールドランクに。',
  },
  {
    icon: IconHeadset,
    title: '通報・ブロック対応',
    desc: '不快な相手は即座に非表示化でき、運営へ通報できます。',
  },
  {
    icon: IconReceipt,
    title: '明朗な料金体系',
    desc: '成婚料や煩雑なポイント課金はなく、事前に料金を確認できます。',
  },
]

const FAQS = [
  {
    q: '初期登録にはどのくらいの情報を記入しますか？',
    a: 'ニックネーム・メールアドレス・パスワードの3項目だけ、約30秒で無料登録できます。登録後すぐにお相手のプロフィール閲覧や「いいね！」ができ、メッセージ送信にはマッチ成立と本人確認の承認が必要です。提出書類に応じた信頼ランク（ゴールドリング等）も表示されます。',
  },
  {
    q: '婚活専用とのことですが、相談所のようなアドバイザーがつきますか？',
    a: 'サイト内で個々の活動が完結します。本格的な伴走をご希望の場合は、結婚相談所EXMarry®の「12ヶ月成婚パック」もご検討いただけます。',
  },
  {
    q: '証明書類はどのようなものが必要ですか？',
    a: 'メッセージの送信には身分証明書の審査が必要です。提出できる書類（身分・独身・年収・卒業）と審査状況はプロフィール編集画面で確認できます。',
  },
  {
    q: '恋愛偏差値®（LCIQ）診断は必ず受ける必要がありますか？',
    a: '任意ですが、ぜひお試しください。同一基準の診断結果をもとに相性やお互いの傾向を把握でき、ゆとりあるコミュニケーションにつながります。',
  },
  {
    q: '恋愛偏差値®を向上させるサポートはありますか？',
    a: '診断結果をもとに考え方や行動基準をサポートします。無料の記事から講座まで幅広くご用意しています。',
  },
  {
    q: 'プロフィール写真は何枚まで掲載できますか？',
    a: '最大5枚まで掲載できます。プロフィール編集で先頭にした写真がメイン写真になります。',
  },
  {
    q: '目的と違う話をする相手やしつこい相手は通報できますか？',
    a: '通報制度があります。内容・頻度によっては強制退会等の措置を行いますので、安心してご活用ください。',
  },
  {
    q: '友人・知人を見つけたときに非表示にできますか？',
    a: 'ブロック機能を使えば双方で非表示になり、お相手からプロフィールが見られることはありません。',
  },
  {
    q: 'なかなかマッチングしないときのコツはありますか？',
    a: 'まずはプロフィールや写真を見直してみましょう。飾らず素直な自己紹介や、明るい表情の写真にするだけでも印象が大きく変わります。',
  },
  {
    q: '自分磨きをサポートするサービスはありますか？',
    a: 'グループの「TRY SUPPORT」ポータルサイトで内面・外見を磨く各種サービスをご案内しています。',
  },
  {
    q: 'サイト内で結婚相手が見つかった場合、成婚料などの追加費用はかかりますか？',
    a: '成婚時の追加料金はありません。有料プランと追加オプションの料金は購入画面で事前に確認できます。',
  },
]

const NAV_LINKS = [
  { href: '#features', label: 'EXMATCHの特徴' },
  { href: '#preview', label: 'お相手イメージ' },
  { href: '#voices', label: 'お客様の声' },
  { href: '#price', label: 'ご利用料金' },
  { href: '#security', label: '安心・安全' },
  { href: '#faq', label: 'よくある質問' },
]

function toggleFaq(idx) {
  openFaq.value = openFaq.value === idx ? -1 : idx
}

function jumpToSection(href) {
  navOpen.value = false
  const el = document.querySelector(href)
  if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

onMounted(() => {
  document.body.classList.add('lp-scroll')
  fetchCheckoutOffer()
    .then((data) => {
      offer.value = data
    })
    .catch(() => {})
})

onUnmounted(() => {
  document.body.classList.remove('lp-scroll')
})
</script>

<template>
  <div class="lp-backdrop">
    <div id="home" class="lp-shell">
      <!-- Sticky Topbar -->
      <header class="lp-header">
        <div class="lp-header__inner">
          <a href="#home" class="lp-logo" aria-label="EXMATCH ホーム">
            <img src="/img/logo.svg" alt="EXMATCH" />
          </a>

          <nav class="lp-header__nav" aria-label="メインメニュー">
            <a
              v-for="link in NAV_LINKS"
              :key="link.href"
              :href="link.href"
              class="lp-header__nav-link"
              @click.prevent="jumpToSection(link.href)"
            >
              {{ link.label }}
            </a>
          </nav>

          <div class="lp-header__actions">
            <router-link :to="loginHref" class="lp-login-pill">ログイン</router-link>
            <router-link to="/signup" class="lp-signup-pill">無料登録</router-link>
            <button
              type="button"
              class="lp-menu-btn"
              aria-label="メニューを開く"
              :aria-expanded="navOpen"
              @click="navOpen = true"
            >
              <IconMenu2 :size="22" :stroke-width="1.75" aria-hidden="true" />
            </button>
          </div>
        </div>
      </header>

      <main class="lp-main">
        <!-- Hero: 2人が歩く未来イメージKV -->
        <section class="lp-hero" aria-labelledby="lp-hero-title">
          <div class="lp-hero__visual">
            <img
              src="/img/kv.webp"
              alt="緑の並木道を並んで歩く二人"
              class="lp-hero__img"
              fetchpriority="high"
            />
            <div class="lp-hero__scrim" aria-hidden="true" />
            <div class="lp-hero__overlay">
              <span class="lp-hero__eyebrow">EXMarry® 運営の真剣婚活</span>
              <h1 id="lp-hero-title" class="lp-hero__title">
                本気で出会う。<br />相性から始める未来。
              </h1>
              <p class="lp-hero__desc">
                ちゃんとした人と出会い、そのために成長する。LCIQ®と本人確認で、誠実な出会いをお届けします。
              </p>
            </div>
          </div>

          <div class="lp-hero__card-wrap">
            <div class="lp-hero__panel">
              <div class="lp-hero__pc-head">
                <span class="lp-hero__pc-eyebrow">EXMarry® 運営の真剣婚活</span>
                <p class="lp-hero__pc-title" aria-hidden="true">本気で出会う</p>
                <p class="lp-hero__pc-sub" aria-hidden="true">
                  ちゃんとした人と出会う。<br />
                  そのためにちゃんと成長する。<br />
                  LCIQ®と本人確認で、誠実な出会いをお届けします。
                </p>
              </div>

              <div class="lp-cta-stack">
                <router-link to="/signup" class="lp-btn-primary">
                  <span>無料で登録をはじめる</span>
                  <IconChevronRight :size="18" :stroke-width="2" aria-hidden="true" />
                </router-link>
                <router-link :to="loginHref" class="lp-btn-secondary">
                  すでにアカウントをお持ちの方（ログイン）
                </router-link>
              </div>

              <div class="lp-hero__trust">
                <div class="lp-trust-chip">
                  <IconSparkles :size="16" :stroke-width="1.75" aria-hidden="true" />
                  <span>LCIQ相性診断</span>
                </div>
                <div class="lp-trust-chip">
                  <IconShieldCheck :size="16" :stroke-width="1.75" aria-hidden="true" />
                  <span>公的書類確認</span>
                </div>
                <div class="lp-trust-chip">
                  <IconHeart :size="16" :stroke-width="1.75" aria-hidden="true" />
                  <span>成婚料 0円</span>
                </div>
              </div>
            </div>
          </div>
        </section>

        <!-- Features -->
        <section id="features" class="lp-section lp-section--surface" aria-labelledby="lp-features-title">
          <div class="lp-section__inner">
            <div class="lp-section-head">
              <span class="lp-eyebrow lp-eyebrow--lciq">EXMATCHの特徴</span>
              <h2 id="lp-features-title" class="lp-section-title">
                本気だけど、手軽に始められる婚活
              </h2>
              <p class="lp-section-lead">
                総合婚活サービス EXMarry® の知見をもとに、ライト登録から段階的に安心してステップアップできる設計です。
              </p>
            </div>

            <div class="lp-feature-list">
              <article v-for="(item, idx) in FEATURES" :key="idx" class="lp-card lp-feature-card">
                <div class="lp-feature-card__img">
                  <img :src="item.img" alt="" loading="lazy" />
                </div>
                <div class="lp-feature-card__body">
                  <span class="lp-eyebrow">{{ item.eyebrow }}</span>
                  <h3 class="lp-feature-card__title">{{ item.title }}</h3>
                  <p class="lp-feature-card__text">{{ item.text }}</p>
                </div>
              </article>
            </div>
          </div>
        </section>

        <!-- Member Preview -->
        <section id="preview" class="lp-section" aria-labelledby="lp-preview-title">
          <div class="lp-section__inner">
            <div class="lp-section-head">
              <span class="lp-eyebrow">お相手イメージ</span>
              <h2 id="lp-preview-title" class="lp-section-title">
                真剣に結婚を考える会員が活動中
              </h2>
              <p class="lp-section-lead">
                プライバシーを守るため、未登録ページでは写真をぼかして表示しています。無料登録するとすぐにお相手のプロフィールをご覧いただけます。
              </p>
            </div>

            <div class="lp-seg" role="tablist" aria-label="サンプル会員の性別切替">
              <button
                type="button"
                role="tab"
                class="lp-seg__btn"
                :class="{ 'is-active': currentLoop === 'female' }"
                :aria-selected="currentLoop === 'female'"
                @click="setLoop('female')"
              >
                女性イメージ
              </button>
              <button
                type="button"
                role="tab"
                class="lp-seg__btn"
                :class="{ 'is-active': currentLoop === 'male' }"
                :aria-selected="currentLoop === 'male'"
                @click="setLoop('male')"
              >
                男性イメージ
              </button>
            </div>

            <div class="lp-marquee" aria-label="所属会員イメージの自動スライド">
              <div :key="currentLoop" class="lp-marquee__track">
                <div class="lp-marquee__group">
                  <router-link
                    v-for="u in visibleProfiles"
                    :key="u.id"
                    to="/signup"
                    class="lp-sample-card photo-blurred-wrap"
                    aria-label="無料登録してお相手を見る"
                  >
                    <img :src="u.img" alt="" loading="lazy" class="photo-blurred-img" />
                    <span class="lp-sample-card__pill">
                      <IconLock :size="12" :stroke-width="2" aria-hidden="true" />
                      <span>無料登録で見る</span>
                    </span>
                  </router-link>
                </div>
                <div class="lp-marquee__group" aria-hidden="true">
                  <router-link
                    v-for="u in visibleProfiles"
                    :key="`${u.id}-dup`"
                    to="/signup"
                    tabindex="-1"
                    class="lp-sample-card photo-blurred-wrap"
                  >
                    <img :src="u.img" alt="" loading="lazy" class="photo-blurred-img" />
                    <span class="lp-sample-card__pill">
                      <IconLock :size="12" :stroke-width="2" aria-hidden="true" />
                      <span>無料登録で見る</span>
                    </span>
                  </router-link>
                </div>
              </div>
            </div>
          </div>
        </section>

        <!-- Voices -->
        <section id="voices" class="lp-section lp-section--surface" aria-labelledby="lp-voices-title">
          <div class="lp-section__inner">
            <div class="lp-section-head">
              <span class="lp-eyebrow">お客様の声</span>
              <h2 id="lp-voices-title" class="lp-section-title">真剣に向き合えたという声</h2>
            </div>

            <div class="lp-voice-list">
              <article v-for="(voice, idx) in VOICES" :key="idx" class="lp-card lp-voice-card">
                <div class="lp-voice-card__head">
                  <img :src="voice.img" alt="" loading="lazy" class="lp-voice-card__avatar" />
                  <h3 class="lp-voice-card__title">{{ voice.title }}</h3>
                </div>
                <p class="lp-voice-card__body">{{ voice.body }}</p>
              </article>
            </div>
          </div>
        </section>

        <!-- Pricing -->
        <section id="price" class="lp-section" aria-labelledby="lp-price-title">
          <div class="lp-section__inner">
            <div class="lp-section-head">
              <span class="lp-eyebrow">ご利用料金</span>
              <h2 id="lp-price-title" class="lp-section-title">シンプルで明朗な料金プラン</h2>
              <p class="lp-section-lead">
                男女共通料金・自動更新なし（期間終了後は自動でフリープランへ移行）・成婚料0円。まずは無料プランからお試しいただけます。
              </p>
              <p class="lp-footnote">
                ※一般的な結婚相談所の成婚までの費用中央値は約30万円前後（当社調べ：初期費用・月会費・成婚料の合算）。
              </p>
            </div>

            <div class="lp-plan-grid">
              <!-- Free Plan -->
              <div class="lp-card lp-plan-card">
                <div class="lp-plan-card__head">
                  <h3 class="lp-plan-card__name">フリープラン</h3>
                  <div class="lp-plan-card__price tabular-nums">
                    <span class="lp-plan-card__yen">0</span>
                    <span class="lp-plan-card__unit">円 / 月</span>
                  </div>
                </div>
                <ul class="lp-check-list">
                  <li v-for="line in FREE_FEATURES" :key="line">
                    <IconCheck :size="16" :stroke-width="2.2" class="lp-check-icon" aria-hidden="true" />
                    <span>{{ line }}</span>
                  </li>
                </ul>
              </div>

              <!-- Standard 1M -->
              <div class="lp-card lp-plan-card lp-plan-card--highlight">
                <div class="lp-plan-card__head">
                  <h3 class="lp-plan-card__name">スタンダード（1ヶ月）</h3>
                  <div class="lp-plan-card__price tabular-nums">
                    <span class="lp-plan-card__yen">4,500</span>
                    <span class="lp-plan-card__unit">円 / 月</span>
                  </div>
                </div>
                <p class="lp-section-lead">
                  本人確認の承認後、マッチしたお相手と無制限でメッセージを続けられます。
                </p>
              </div>
            </div>

            <div class="lp-pack-grid">
              <div v-for="pack in PACKS" :key="pack.key" class="lp-card lp-pack-row">
                <div class="lp-pack-row__meta">
                  <span class="lp-pack-row__name">{{ pack.label }}</span>
                  <span class="lp-pack-row__total tabular-nums">一括 {{ pack.total }}円</span>
                  <span v-if="offer?.bonus_months?.[pack.key]" class="lp-campaign-pill tabular-nums">
                    オープニング特典 +{{ offer.bonus_months[pack.key] }}ヶ月無料
                  </span>
                </div>
                <div class="lp-pack-row__price tabular-nums">
                  <div class="lp-pack-row__monthly">{{ pack.monthly }}円</div>
                  <span class="lp-plan-card__unit">月額換算</span>
                </div>
              </div>
            </div>

            <!-- Plus Profile Option -->
            <div class="lp-card lp-plan-card lp-plan-card--option">
              <div class="lp-plan-card__head">
                <h3 class="lp-plan-card__name">プラスプロフィール（オプション）</h3>
                <div v-if="offer" class="lp-option-price-row tabular-nums">
                  <span v-if="offer.option_discount" class="lp-campaign-pill">50% OFF</span>
                  <span v-if="offer.option_discount" class="lp-strike">1,500円</span>
                  <div class="lp-plan-card__price">
                    <span class="lp-plan-card__yen">{{ offer.option_discount ? '750' : '1,500' }}</span>
                    <span class="lp-plan-card__unit">円 / 月</span>
                  </div>
                </div>
                <div v-else class="lp-plan-card__price tabular-nums">
                  <span class="lp-plan-card__yen">1,500</span>
                  <span class="lp-plan-card__unit">円 / 月</span>
                </div>
              </div>
              <ul class="lp-check-list">
                <li>
                  <IconCheck :size="16" :stroke-width="2.2" class="lp-check-icon" aria-hidden="true" />
                  <span>本人確認済み・マッチ成立・公開同意済みの相手のプラスプロフィールを閲覧できます</span>
                </li>
              </ul>
            </div>

            <div class="lp-price-cta">
              <router-link to="/signup" class="lp-btn-primary">
                <span>無料で登録をはじめる</span>
                <IconChevronRight :size="18" :stroke-width="2" aria-hidden="true" />
              </router-link>
            </div>
          </div>
        </section>

        <!-- Security -->
        <section id="security" class="lp-section lp-section--surface" aria-labelledby="lp-sec-title">
          <div class="lp-section__inner">
            <div class="lp-section-head">
              <span class="lp-eyebrow">安心・安全</span>
              <h2 id="lp-sec-title" class="lp-section-title">安心して活動できる仕組み</h2>
              <p class="lp-section-lead">本人確認、通報、ブロックの基本対策を標準で備えています。</p>
            </div>

            <div class="lp-sec-grid">
              <div v-for="sec in SECURITY_ITEMS" :key="sec.title" class="lp-card lp-sec-card">
                <span class="lp-sec-card__icon" aria-hidden="true">
                  <component :is="sec.icon" :size="20" :stroke-width="1.75" />
                </span>
                <h3 class="lp-sec-card__title">{{ sec.title }}</h3>
                <p class="lp-sec-card__desc">{{ sec.desc }}</p>
              </div>
            </div>
          </div>
        </section>

        <!-- FAQ -->
        <section id="faq" class="lp-section" aria-labelledby="lp-faq-title">
          <div class="lp-section__inner">
            <div class="lp-section-head">
              <span class="lp-eyebrow">FAQ</span>
              <h2 id="lp-faq-title" class="lp-section-title">よくある質問</h2>
            </div>

            <div class="lp-faq-list">
              <div v-for="(item, idx) in FAQS" :key="item.q" class="lp-faq-item">
                <button
                  type="button"
                  class="lp-faq-trigger"
                  :aria-expanded="openFaq === idx"
                  @click="toggleFaq(idx)"
                >
                  <span>{{ item.q }}</span>
                  <IconChevronDown
                    :size="18"
                    :stroke-width="1.75"
                    class="lp-faq-chevron"
                    :class="{ 'is-open': openFaq === idx }"
                    aria-hidden="true"
                  />
                </button>
                <div v-show="openFaq === idx" class="lp-faq-answer">
                  <p>{{ item.a }}</p>
                </div>
              </div>
            </div>
          </div>
        </section>

        <!-- Bottom CTA + EXMarry info -->
        <section class="lp-section lp-section--surface lp-section--closing">
          <div class="lp-section__inner">
            <div class="lp-closing-banner">
              <h2 class="lp-closing-banner__title">まずは無料登録で、お相手を見てみませんか？</h2>
              <p class="lp-closing-banner__desc">約30秒の無料登録ですぐにお相手のプロフィールをご覧いただけます。</p>
              <div class="lp-cta-stack lp-closing-banner__cta">
                <router-link to="/signup" class="lp-btn-primary lp-btn-primary--inverse">
                  <span>無料で登録をはじめる</span>
                  <IconChevronRight :size="18" :stroke-width="2" aria-hidden="true" />
                </router-link>
              </div>
            </div>

            <div class="lp-card lp-partner-card">
              <div class="lp-partner-card__body">
                <h2 class="lp-partner-card__title">結婚相談所 EXMarry のご案内</h2>
                <p class="lp-partner-card__desc">
                  専任の伴走サポートを受けながら結婚を目指したい方は、運営元の結婚相談所 EXMarry もご検討ください。
                </p>
              </div>
              <a
                href="https://exmarry.jp/"
                target="_blank"
                rel="noopener noreferrer"
                class="lp-btn-secondary lp-partner-card__btn"
              >
                <span>EXMarry 公式サイトを見る</span>
                <IconExternalLink :size="16" :stroke-width="1.75" aria-hidden="true" />
              </a>
            </div>
          </div>
        </section>
      </main>

      <!-- Footer -->
      <footer class="lp-footer">
        <ul class="lp-footer__links">
          <li><a href="https://j-mz.jp/" target="_blank" rel="noopener noreferrer">会社概要</a></li>
          <li>
            <a v-if="termsUrl" :href="termsUrl" target="_blank" rel="noopener noreferrer">利用規約</a>
            <router-link v-else to="/contact" title="公開準備中">利用規約</router-link>
          </li>
          <li>
            <a v-if="privacyUrl" :href="privacyUrl" target="_blank" rel="noopener noreferrer">プライバシーポリシー</a>
            <router-link v-else to="/contact" title="公開準備中">プライバシーポリシー</router-link>
          </li>
          <li>
            <a v-if="salesDisclosureUrl" :href="salesDisclosureUrl" target="_blank" rel="noopener noreferrer">特定商取引法に基づく表示</a>
            <router-link v-else to="/contact" title="公開準備中">特定商取引法に基づく表示</router-link>
          </li>
          <li><router-link to="/contact">お問い合わせ</router-link></li>
        </ul>
        <a href="#home" class="lp-footer__logo" aria-label="トップへ戻る">
          <img src="/img/logo.svg" alt="EXMATCH" />
        </a>
        <p class="lp-footer__cr">&copy; EXMATCH</p>
      </footer>

      <!-- Navigation BottomSheet -->
      <BottomSheet v-model="navOpen" title="メニュー">
        <nav class="lp-sheet-nav" aria-label="ページ内メニュー">
          <a
            v-for="link in NAV_LINKS"
            :key="link.href"
            :href="link.href"
            class="lp-sheet-link"
            @click.prevent="jumpToSection(link.href)"
          >
            <span>{{ link.label }}</span>
            <IconChevronRight :size="18" :stroke-width="1.75" aria-hidden="true" />
          </a>
        </nav>

        <div class="lp-sheet-cta">
          <router-link to="/signup" class="lp-btn-primary" @click="navOpen = false">
            無料で登録をはじめる
          </router-link>
          <router-link :to="loginHref" class="lp-btn-secondary" @click="navOpen = false">
            ログイン
          </router-link>
        </div>
      </BottomSheet>
    </div>
  </div>
</template>
