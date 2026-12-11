<!-- src/views/NotFound.vue -->
<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { IconArrowLeft, IconCompass } from '@tabler/icons-vue'
import StateFeedback from '@/components/StateFeedback.vue'
import { useAuth } from '@/stores/useAuth'

const router = useRouter()
const auth = useAuth()

const homeTarget = computed(() => (auth.isAuthed ? '/search' : '/home'))
const homeLabel = computed(() => (auth.isAuthed ? 'お相手を探すへ戻る' : 'トップページへ戻る'))
const canGoBack = computed(() => typeof window !== 'undefined' && window.history.length > 1)

function goHome() {
  router.push(homeTarget.value)
}

function goBack() {
  if (canGoBack.value) {
    router.back()
  } else {
    goHome()
  }
}
</script>

<template>
  <div class="app-backdrop">
    <div class="app-shell guest-shell">
      <main class="main-scroll nf-scroll">
        <div class="nf-page">
          <header class="nf-brand">
            <router-link :to="homeTarget" class="nf-brand__logo">EXMATCH</router-link>
          </header>

          <section class="nf-card" aria-labelledby="nf-code">
            <p id="nf-code" class="nf-code tabular-nums">404 NOT FOUND</p>

            <StateFeedback
              state="empty"
              variant="compact"
              :icon="IconCompass"
              title="ページが見つかりませんでした"
              message="お探しのページは移動または削除された可能性があります。URLをご確認のうえ、お戻りください。"
            >
              <template #actions>
                <div class="nf-actions">
                  <router-link :to="homeTarget" class="nf-primary-cta">
                    {{ homeLabel }}
                  </router-link>
                  <button
                    v-if="canGoBack"
                    type="button"
                    class="nf-secondary-cta"
                    @click="goBack"
                  >
                    <IconArrowLeft :size="18" :stroke-width="1.75" aria-hidden="true" />
                    <span>前のページに戻る</span>
                  </button>
                </div>
              </template>
            </StateFeedback>
          </section>
        </div>
      </main>
    </div>
  </div>
</template>

<style scoped>
.nf-scroll {
  padding-inline: var(--space-4);
}

.nf-page {
  min-height: 100%;
  padding: var(--space-8) 0 var(--space-10);
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: var(--space-6);
}

.nf-brand {
  text-align: center;
}

.nf-brand__logo {
  font-size: var(--text-2xl);
  font-weight: 700;
  letter-spacing: 0.08em;
  color: var(--brand-primary);
  text-decoration: none;
  min-height: var(--tap-min);
  display: inline-flex;
  align-items: center;
}

.nf-card {
  width: 100%;
  max-width: 480px;
  margin-inline: auto;
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-card);
  padding: var(--space-6) var(--space-4) var(--space-5);
  display: flex;
  flex-direction: column;
  align-items: center;
}

.nf-code {
  margin: 0;
  padding: var(--space-1) var(--space-3);
  border-radius: var(--radius-pill);
  background: var(--brand-primary-soft);
  color: var(--brand-primary);
  font-size: var(--text-xs);
  font-weight: 700;
  letter-spacing: 0.08em;
}

.nf-actions {
  width: 100%;
  min-width: 240px;
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.nf-primary-cta {
  width: 100%;
  min-height: var(--cta-h);
  padding: var(--space-3) var(--space-5);
  border-radius: var(--radius-pill);
  background: var(--brand-primary);
  color: var(--text-inverse);
  font-size: var(--text-md);
  font-weight: 600;
  text-decoration: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  user-select: none;
  transition: background-color var(--dur-fast) var(--ease-standard);
}

.nf-primary-cta:hover {
  background: var(--brand-primary-hover);
  color: var(--text-inverse);
}

.nf-secondary-cta {
  width: 100%;
  min-height: var(--tap-min);
  padding: var(--space-2) var(--space-5);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-pill);
  background: var(--bg-surface);
  color: var(--text-primary);
  font-size: var(--text-md);
  font-weight: 600;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-2);
  user-select: none;
  transition: background-color var(--dur-fast) var(--ease-standard),
              border-color var(--dur-fast) var(--ease-standard);
}

.nf-secondary-cta:hover {
  background: var(--bg-subtle);
  border-color: var(--border-strong);
}
</style>
