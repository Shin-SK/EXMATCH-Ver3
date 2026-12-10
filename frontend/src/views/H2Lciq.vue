<!-- src/views/H2Lciq.vue -->
<script setup>
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import {
  IconChevronLeft,
  IconChevronRight,
  IconExternalLink,
  IconSparkles,
} from '@tabler/icons-vue'

const router = useRouter()

const LCIQ_URL = 'https://lciq-diagnosis.com/home?agent_id=0672689'

const FACTORS = ['認識力', '表現力', '楽転力', '共感力', '魅了力', '継続力']

const GUIDE_SHOTS = [
  { step: 'STEP 1', src: '/img/h2LCIQ_1.png', alt: 'LCIQ診断画面ステップ1' },
  { step: 'STEP 2', src: '/img/h2LCIQ_2.png', alt: 'LCIQ診断画面ステップ2' },
  { step: 'STEP 3', src: '/img/h2LCIQ_3.png', alt: 'LCIQ診断画面ステップ3' },
]

function goBack() {
  if (window.history.length > 1) {
    router.back()
  } else {
    router.push({ name: 'mypage' })
  }
}

onMounted(() => {
  document.title = 'LCIQスコアはどうやってはかるの？'
})
</script>

<template>
  <section class="lciq-guide">
    <header class="lciq-topbar">
      <button type="button" class="lciq-icon-btn" aria-label="戻る" @click="goBack">
        <IconChevronLeft :size="22" :stroke-width="2" aria-hidden="true" />
      </button>
      <h1 class="lciq-topbar__title">LCIQ診断ガイド</h1>
      <span class="lciq-topbar__spacer" aria-hidden="true" />
    </header>

    <div class="lciq-body">
      <!-- Intro & Direct CTA -->
      <section class="lciq-hero">
        <span class="lciq-pill">
          <IconSparkles :size="14" :stroke-width="2" aria-hidden="true" />
          <span>LCIQ® 恋愛力診断</span>
        </span>
        <h2 class="lciq-hero__title">LCIQスコアのはかりかた</h2>
        <p class="lciq-hero__desc">
          6つの恋愛力を可視化し、二人の関係づくりを助ける相性ガイドとして活用できます。専用ページから気軽に診断してみましょう。
        </p>
        <a
          :href="LCIQ_URL"
          target="_blank"
          rel="noopener noreferrer"
          class="lciq-btn-soft"
        >
          <span>LCIQ診断ページへ進む（無料・約5〜10分）</span>
          <IconExternalLink :size="16" :stroke-width="1.75" aria-hidden="true" />
        </a>
      </section>

      <!-- What is LCIQ -->
      <section class="lciq-card">
        <h2 class="lciq-card__title">LCIQとは？</h2>
        <p class="lciq-card__text">
          恋愛に関連する6つの力をバランスよく可視化し、自分の強みや心地よい関係づくりのヒントを知ることができます。
        </p>

        <div class="lciq-factors">
          <div v-for="factor in FACTORS" :key="factor" class="lciq-factor-chip">
            {{ factor }}
          </div>
        </div>

        <div class="lciq-media">
          <img src="/img/honki-1.webp" alt="LCIQ診断のイメージ" loading="lazy" />
        </div>

        <p class="lciq-card__text">
          LCIQ®診断は、結果を見るだけでなく、その先の心構えや日々のコミュニケーションのヒントにもつながる診断システムです。
        </p>

        <div class="lciq-media">
          <img src="/img/honki-4.webp" alt="コミュニケーションのイメージ" loading="lazy" />
        </div>
      </section>

      <!-- How to register -->
      <section class="lciq-card">
        <h2 class="lciq-card__title">診断から登録までの流れ</h2>
        <p class="lciq-card__text">
          公式サイトで診断を受けたあと、結果画面のスコアとスクリーンショットをプロフィールに登録します。
        </p>

        <div class="lciq-shots no-scrollbar">
          <figure v-for="shot in GUIDE_SHOTS" :key="shot.step" class="lciq-shot">
            <figcaption class="lciq-shot__step tabular-nums">{{ shot.step }}</figcaption>
            <img :src="shot.src" :alt="shot.alt" loading="lazy" />
          </figure>
        </div>

        <a
          :href="LCIQ_URL"
          target="_blank"
          rel="noopener noreferrer"
          class="lciq-btn-soft"
        >
          <span>公式サイトで診断を受ける（無料・約5〜10分）</span>
          <IconExternalLink :size="16" :stroke-width="1.75" aria-hidden="true" />
        </a>
      </section>

      <!-- Screenshot guide -->
      <section class="lciq-card">
        <h2 class="lciq-card__title">結果画面のスクリーンショット</h2>
        <div class="lciq-media lciq-media--contain">
          <img src="/img/h2LCIQ_4.png" alt="スクリーンショットの保存箇所" loading="lazy" />
        </div>

        <div class="lciq-note-box">
          <p class="lciq-note-box__title">今のスコアが低くても大丈夫です</p>
          <p class="lciq-note-box__desc">
            LCIQ®は採点や合否ではなく、よりよい関係を築くための指標です。少しの意識で何度でも高めていけます。
          </p>
        </div>
      </section>

      <!-- Return to ProfileEdit -->
      <section class="lciq-card">
        <h2 class="lciq-card__title">プロフィール編集で登録しよう</h2>
        <p class="lciq-card__text">
          診断が終わったら、プロフィール編集画面からスコアや画像を登録してください。
        </p>
        <router-link :to="{ name: 'profile-edit', query: { tab: 'verify' } }" class="lciq-btn-primary">
          <span>LCIQスコア・画像を登録する</span>
          <IconChevronRight :size="18" :stroke-width="2" aria-hidden="true" />
        </router-link>
      </section>

      <p class="lciq-signoff">誠実な出会いが、ここから始まります。</p>
    </div>
  </section>
</template>
