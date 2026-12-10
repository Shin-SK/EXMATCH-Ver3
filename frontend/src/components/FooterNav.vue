<script setup>
import { computed, onBeforeUnmount, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import { IconHeart, IconMessages, IconSearch, IconUser } from '@tabler/icons-vue'
import { useAuth } from '@/stores/useAuth'
import { useUnread } from '@/stores/useUnread'

const auth = useAuth()
const unread = useUnread()
const route = useRoute()

onMounted(() => {
  if (auth.isAuthed) unread.startPolling(8000)
})
watch(() => auth.isAuthed, (v) => {
  if (v) unread.startPolling(8000)
  else unread.stopPolling()
})
// フォーカス画面（詳細・チャット・編集）遷移でアンマウントされても認証中はポーリングを無駄にリセットしない
onBeforeUnmount(() => {
  if (!auth.isAuthed) unread.stopPolling()
})

const SEARCH_ROUTES = new Set(['search', 'user-detail'])
const LIKES_ROUTES = new Set(['likes-hub', 'liked', 'likes-sent', 'matches'])
const CHATS_ROUTES = new Set(['chats', 'chat-room'])
const MYPAGE_ROUTES = new Set([
  'mypage',
  'footprints',
  'blocks',
  'plan-success',
  'h2lciq',
  'questions',
  'contact',
])

const routeName = computed(() => String(route.name || ''))
const isSearchActive = computed(() => SEARCH_ROUTES.has(routeName.value))
const isLikesActive = computed(() => LIKES_ROUTES.has(routeName.value))
const isChatsActive = computed(() => CHATS_ROUTES.has(routeName.value))
const isMypageActive = computed(() => MYPAGE_ROUTES.has(routeName.value))

const unreadText = computed(() => (unread.count > 99 ? '99+' : String(unread.count)))
</script>

<template>
  <footer class="app-footer-fixed">
    <nav class="footer-nav" aria-label="メインナビゲーション">
      <ul class="nav-items">
        <li>
          <router-link
            to="/search"
            class="nav-item"
            :class="{ 'is-active': isSearchActive }"
            :aria-current="isSearchActive ? 'page' : undefined"
          >
            <span class="nav-icon-wrap">
              <IconSearch :size="22" :stroke-width="isSearchActive ? 2 : 1.75" aria-hidden="true" />
            </span>
            <span class="nav-label">探す</span>
          </router-link>
        </li>
        <li>
          <router-link
            to="/likes"
            class="nav-item"
            :class="{ 'is-active': isLikesActive }"
            :aria-current="isLikesActive ? 'page' : undefined"
          >
            <span class="nav-icon-wrap">
              <IconHeart :size="22" :stroke-width="isLikesActive ? 2 : 1.75" aria-hidden="true" />
            </span>
            <span class="nav-label">いいね</span>
          </router-link>
        </li>
        <li>
          <router-link
            to="/chats"
            class="nav-item"
            :class="{ 'is-active': isChatsActive }"
            :aria-current="isChatsActive ? 'page' : undefined"
          >
            <span class="nav-icon-wrap">
              <IconMessages :size="22" :stroke-width="isChatsActive ? 2 : 1.75" aria-hidden="true" />
              <span v-if="unread.count" class="unread-pill tabular-nums">
                <span class="visually-hidden">未読</span>{{ unreadText }}
              </span>
            </span>
            <span class="nav-label">チャット</span>
          </router-link>
        </li>
        <li>
          <router-link
            to="/mypage"
            class="nav-item"
            :class="{ 'is-active': isMypageActive }"
            :aria-current="isMypageActive ? 'page' : undefined"
          >
            <span class="nav-icon-wrap">
              <IconUser :size="22" :stroke-width="isMypageActive ? 2 : 1.75" aria-hidden="true" />
            </span>
            <span class="nav-label">マイページ</span>
          </router-link>
        </li>
      </ul>
    </nav>
  </footer>
</template>

<style scoped>
.footer-nav {
  width: 100%;
  max-width: 640px;
  margin-inline: auto;
  min-height: var(--bottom-nav-h);
  padding: var(--space-1) var(--space-2);
  display: flex;
  align-items: center;
}

.nav-items {
  width: 100%;
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: var(--space-1);
  list-style: none;
  margin: 0;
  padding: 0;
}

.nav-items li {
  display: flex;
  justify-content: center;
}

.nav-item {
  width: 100%;
  min-width: var(--tap-min);
  min-height: var(--tap-min);
  padding: 6px var(--space-2);
  border: 0;
  border-radius: var(--radius-md);
  background: transparent;
  color: var(--text-muted);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: var(--space-1);
  text-decoration: none;
  user-select: none;
  -webkit-tap-highlight-color: transparent;
  transition: color var(--dur-fast) var(--ease-standard),
              background-color var(--dur-fast) var(--ease-standard);
}

.nav-item:hover {
  color: var(--brand-primary);
}

.nav-item.is-active {
  color: var(--brand-primary);
  background: var(--brand-primary-soft);
}

.nav-icon-wrap {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  line-height: 1;
}

.nav-label {
  font-size: var(--text-xs);
  font-weight: 500;
  line-height: 1.2;
  white-space: nowrap;
}

.nav-item.is-active .nav-label {
  font-weight: 600;
}

.unread-pill {
  position: absolute;
  top: -5px;
  right: -8px;
  min-width: 18px;
  height: 18px;
  padding: 0 5px;
  border-radius: var(--radius-pill);
  background: var(--status-danger);
  color: var(--text-inverse);
  font-size: var(--text-xs);
  font-weight: 600;
  line-height: 18px;
  text-align: center;
  white-space: nowrap;
  box-shadow: 0 0 0 2px var(--bg-surface);
}
</style>
