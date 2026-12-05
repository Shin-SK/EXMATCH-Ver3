// src/router.js
import { createRouter, createWebHistory } from 'vue-router'
import { useAuth } from '@/stores/useAuth'
import { useUser } from '@/stores/useUser'

const APP_NAME = 'EXMATCH'

const routes = [
  {
    path: '/',
    component: () => import('@/layouts/MainLayout.vue'),
    children: [
      { path: '', redirect: () => (useAuth().isAuthed ? '/search' : '/home') },
      { path: 'search', name: 'search', component: () => import('@/views/Search.vue'), meta: { title: 'お相手を探す' } },
      { path: 'users/:uid', name: 'user-detail', component: () => import('@/views/UserProfileDetail.vue'), meta: { title: 'プロフィール' }, props: true },
      { path: 'likes', name: 'likes-hub', component: () => import('@/views/LikesHub.vue'), meta: { title: 'いいね', tab: 'received' } },
      { path: 'likes/received', name: 'liked', component: () => import('@/views/LikesHub.vue'), meta: { title: 'もらったいいね', tab: 'received' } },
      { path: 'likes/sent', name: 'likes-sent', component: () => import('@/views/LikesHub.vue'), meta: { title: '送ったいいね', tab: 'sent' } },
      { path: 'matches', name: 'matches', component: () => import('@/views/LikesHub.vue'), meta: { title: 'マッチング', tab: 'matches' } },
      { path: 'chats', name: 'chats', component: () => import('@/views/Chats.vue'), meta: { title: 'メッセージ' } },
      { path: 'chats/:uid', name: 'chat-room', component: () => import('@/views/ChatRoom.vue'), meta: { title: 'トーク' }, props: true },
      { path: 'mypage', name: 'mypage', component: () => import('@/views/MyPage.vue'), meta: { title: 'マイページ' } },
      { path: 'blocks', name: 'blocks', component: () => import('@/views/Blocks.vue'), meta: { title: 'ブロックした相手' } },
      { path: 'footprints', name: 'footprints', component: () => import('@/views/Footprints.vue'), meta: { title: '足あと' } },
      { path: 'profile/edit', name: 'profile-edit', component: () => import('@/views/ProfileEdit.vue'), meta: { title: 'プロフィール編集' } },
      { path: 'contact', name: 'contact', component: () => import('@/views/Contact.vue'), meta: { title: 'お問い合わせ', requiresAuth: false } },
      { path: 'h2lciq', name: 'h2lciq', component: () => import('@/views/H2Lciq.vue'), meta: { title: 'LCIQスコアはどうやってはかるの？', requiresAuth: false, skipOnboarding: true } },
      { path: 'plan/checkout', name: 'plan-checkout', component: () => import('@/views/PlanCheckout.vue'), meta: { title: 'プラン購入' } },
      { path: 'plan/success', name: 'plan-success', component: () => import('@/views/PlanSuccess.vue'), meta: { title: '決済の確認' } },
      { path: 'signup', name: 'signup', component: () => import('@/views/Signup.vue'), meta: { title: 'かんたん新規登録', requiresAuth: false } },
      { path: 'onboarding', name: 'onboarding', component: () => import('@/views/Onboarding.vue'), meta: { title: '初期設定', requiresAuth: true } },
      { path: 'onboarding/required', name: 'onboarding-required', component: () => import('@/views/RequiredQuestions.vue'), meta: { title: 'おすすめ用プロフィール', requiresAuth: true } },
      { path: 'questions', name: 'questions', component: () => import('@/views/Questions.vue'), meta: { title: '質問に答える', requiresAuth: true } },
    ],
  },
  { path: '/password/reset', name: 'password-reset', component: () => import('@/views/PasswordReset.vue'), meta: { title: 'パスワード再設定', requiresAuth: false } },
  { path: '/login', name: 'login', component: () => import('@/views/Login.vue'), meta: { title: 'ログイン', requiresAuth: false } },
  { path: '/home', name: 'home', component: () => import('@/views/Home.vue'), meta: { title: '真剣婚活マッチング', requiresAuth: false } },
  { path: '/:pathMatch(.*)*', name: 'not-found', component: () => import('@/views/NotFound.vue'), meta: { title: 'ページが見つかりません', requiresAuth: false, skipOnboarding: true } },
]

export const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior() {
    return { top: 0 }
  },
})

router.afterEach((to) => {
  const pageTitle = typeof to.meta?.title === 'string' ? to.meta.title.trim() : ''
  document.title = pageTitle ? `${pageTitle}｜${APP_NAME}` : APP_NAME
})

router.beforeEach(async (to) => {
  const auth = useAuth()
  if (!auth.token) auth.initFromStorage()

  if (to.meta.requiresAuth !== false && !auth.isAuthed) {
    return { name: 'login', query: { next: to.fullPath } }
  }
  if ((to.name === 'login' || to.name === 'signup') && auth.isAuthed) {
    return { name: 'search' }
  }
  if (auth.isAuthed && to.meta.skipOnboarding !== true) {
    const user = useUser()
    try {
      if (!user.me) await user.fetchMe()
    } catch (error) {
      if (error?.response?.status === 401) {
        auth.setToken('')
        return { name: 'login', query: { next: to.fullPath } }
      }
    }
  }
})

export default router
