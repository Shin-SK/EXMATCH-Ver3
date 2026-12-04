<script setup>
import { onMounted, onBeforeUnmount, watch, computed, ref } from 'vue'
import SideMenu from '@/components/SideMenu.vue'
import { useAuth } from '@/stores/useAuth'
import { useUnread } from '@/stores/useUnread'

const auth   = useAuth()
const unread = useUnread()
const showMenu = ref(false)

onMounted(() => { if (auth.isAuthed) unread.startPolling(8000) })
watch(() => auth.isAuthed, v => { v ? unread.startPolling(8000) : unread.stopPolling() })
onBeforeUnmount(() => unread.stopPolling())

const unreadText = computed(() => unread.count > 99 ? '99+' : String(unread.count))
</script>

<template>
  <footer class="app-footer-fixed">
    <nav class="container" aria-label="メインメニュー">
      <ul class="nav-items">
        <li>
          <router-link to="/mypage" class="nav-item">
            <IconHome :size="22" aria-hidden="true" />
            マイページ
          </router-link>
        </li>
        <li>
          <router-link to="/search" class="nav-item">
            <IconSearch :size="22" aria-hidden="true" />
            探す
          </router-link>
        </li>
        <li>
          <router-link to="/chats" class="nav-item" :class="{ 'nav-active': $route.name === 'chat-room' }">
            <span class="position-relative">
              <IconMessages :size="22" aria-hidden="true" />
              <span v-if="unread.count" class="position-absolute top-0 start-100 translate-middle badge rounded-pill bg-danger">
                <span class="visually-hidden">未読</span>{{ unreadText }}
              </span>
            </span>
            チャット
          </router-link>
        </li>
        <li>
          <button class="nav-item" type="button" :aria-expanded="showMenu" @click="showMenu = true">
            <IconMenu2 :size="22" aria-hidden="true" />
            メニュー
          </button>
          <SideMenu v-model="showMenu" />
        </li>
      </ul>
    </nav>
  </footer>
</template>

<style scoped>
.nav-items {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  list-style: none;
  margin: 0;
  padding: 0;
}

.nav-item {
  align-items: center;
  background: transparent;
  border: 0;
  border-radius: 8px;
  color: var(--bs-primary);
  display: flex;
  flex-direction: column;
  font-size: .72rem;
  gap: 2px;
  justify-content: center;
  margin-inline: auto;
  min-height: 48px;
  text-decoration: none;
  width: min(100%, 108px);
}

.nav-item.router-link-exact-active,
.nav-item.nav-active {
  background: #edf4f7;
  font-weight: 700;
}
</style>
