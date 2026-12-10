// src/main.js
import { createApp } from 'vue'
import App from './App.vue'
import { router } from './router'
import { setUnauthorizedHandler } from '@/api'
import { useAuth } from '@/stores/useAuth'
import { useUnread } from '@/stores/useUnread'
import { useUser } from '@/stores/useUser'

import { Capacitor } from '@capacitor/core'
import { StatusBar, Style } from '@capacitor/status-bar'
import { registerSW } from 'virtual:pwa-register'

if (!Capacitor.isNativePlatform()) {
  registerSW({ immediate: true })
} else {
  StatusBar.setStyle({ style: Style.Dark }).catch(() => {})
}

// デプロイ直後の旧チャンク参照エラーから1回だけ安全に自動復帰する（無限リロード防止）
const PRELOAD_RELOAD_KEY = 'exmatch:preload-reloaded-at'
window.addEventListener('vite:preloadError', (event) => {
  event.preventDefault()
  try {
    const last = Number(sessionStorage.getItem(PRELOAD_RELOAD_KEY) || 0)
    if (Date.now() - last > 15000) {
      sessionStorage.setItem(PRELOAD_RELOAD_KEY, String(Date.now()))
      window.location.reload()
    }
  } catch {
    // sessionStorage が使えない環境では無限ループを避けるため再読込しない
  }
})

import { createPinia } from 'pinia'

import Avatar from '@/components/Avatar.vue'
import pickAvatar from '@/utils/pickAvatar'

// tabler
import {
  IconMapPin,
  IconHeart,
  IconLocation,
  IconSearch,
  IconHome,
  IconMessages,
  IconMenu2,
  IconSend,
  IconClock,
  IconChevronRight,
  IconUpload,
  IconZoomCheck,
  IconBrandTinder,
  IconPaw,
  IconMail,
  IconConfetti,
  IconProgressHelp,
  IconChevronDown,
} from '@tabler/icons-vue'

import '@/styles/bootstrap.scss'
import '@/styles/main.scss'

const app = createApp(App)
const pinia = createPinia()
app.use(pinia)
app.use(router)
app.use(pickAvatar)

// 401 失効時に未読ポーリング停止＆ストア状態を確実にクリーンアップする
setUnauthorizedHandler(() => {
  const unread = useUnread(pinia)
  unread.stopPolling()
  unread.$reset()
  useUser(pinia).clear()
  useAuth(pinia).setToken('')
})

// tabler
app.component('IconMapPin', IconMapPin)
app.component('IconHeart', IconHeart)
app.component('IconLocation', IconLocation)
app.component('IconSearch', IconSearch)
app.component('IconHome', IconHome)
app.component('IconMessages', IconMessages)
app.component('IconMenu2', IconMenu2)
app.component('IconSend', IconSend)
app.component('IconClock', IconClock)
app.component('IconChevronRight', IconChevronRight)
app.component('IconUpload', IconUpload)
app.component('IconZoomCheck', IconZoomCheck)
app.component('IconBrandTinder', IconBrandTinder)
app.component('IconPaw', IconPaw)
app.component('IconMail', IconMail)
app.component('IconConfetti', IconConfetti)
app.component('IconProgressHelp', IconProgressHelp)
app.component('IconChevronDown', IconChevronDown)

app.component('Avatar', Avatar) // ← <Avatar> をどこでも使えるように
app.mount('#app')
