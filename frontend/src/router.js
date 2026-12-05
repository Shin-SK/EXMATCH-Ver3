// src/router.js
import { createRouter, createWebHistory } from 'vue-router'
import { useAuth } from '@/stores/useAuth'
import { useUser } from '@/stores/useUser'

const routes = [
  {
    path: '/',
    component: () => import('@/layouts/MainLayout.vue'),
    children: [
      { path: '', redirect: () => useAuth().isAuthed ? '/mypage' : '/home' },
      { path: 'mypage',     name: 'mypage',     component: () => import('@/views/MyPage.vue'),   meta:{ title:'MyPage' } },
      { path: 'search',      name: 'search',     component: () => import('@/views/Search.vue'), meta:{ title:'Search' } },
      { path: 'users/:uid', name: 'user-detail', component: () => import('@/views/UserProfileDetail.vue'), meta:{ title:'User' }, props:true },
      { path: 'blocks', name: 'blocks', component: () => import('@/views/Blocks.vue'), meta: { title: 'ブロックした相手' } },
      { path: 'matches', component: () => import('@/views/Matches.vue'), meta: { title: 'Matches' } },
      { path: 'chats',      name: 'chats',      component: () => import('@/views/Chats.vue'),    meta:{ title:'Chats' } },
      { path: 'chats/:uid', name: 'chat-room',  component: () => import('@/views/ChatRoom.vue'), meta:{ title:'Chat' }, props:true },
      { path: 'likes/received',name: 'liked', component: () => import('@/views/LikesReceived.vue'), meta: { title: 'Likes Received' } },
      { path: '/likes/sent', component: () => import('@/views/LikesSent.vue'), meta: { title: 'Likes Sent' } },
      { path: 'footprints', component: () => import('@/views/Footprints.vue'), meta: { title: 'Footprints' } },
      { path: 'profile/edit', name: 'profile-edit', component: () => import('@/views/ProfileEdit.vue'), meta: { title: 'プロフィール編集' } },
      { path: 'contact', name: 'contact', component: () => import('@/views/Contact.vue'), meta:{ title:'お問い合わせ', requiresAuth:false } },
      { path: 'h2lciq', name: 'h2lciq', component: () => import('@/views/H2Lciq.vue'), meta:{ title:'LCIQスコアはどうやってはかるの？', requiresAuth: false, skipOnboarding: true }},
      { path: 'plan/checkout', name: 'plan-checkout', component: () => import('@/views/PlanCheckout.vue'), meta:{ title:'プラン購入' } },
      { path: 'plan/success', name: 'plan-success', component: () => import('@/views/PlanSuccess.vue'), meta:{ title:'決済の確認' } },
      { path: 'signup', name: 'signup', component: () => import('@/views/Signup.vue'), meta:{ title:'新規登録', requiresAuth:false } },
      { path: 'onboarding', name: 'onboarding', component: () => import('@/views/Onboarding.vue'),meta:{ title:'初期設定', requiresAuth:true } },
      { path: 'onboarding/required', name: 'onboarding-required', component: () => import('@/views/RequiredQuestions.vue'), meta:{ title:'おすすめ用プロフィール', requiresAuth:true } },
      { path: 'questions', name: 'questions', component: () => import('@/views/Questions.vue'), meta:{ title:'質問に答える', requiresAuth:true } },

    ],
  },
  { path: '/:pathMatch(.*)*', redirect: '/home'},
  { path: '/password/reset', name: 'password-reset', component: () => import('@/views/PasswordReset.vue'), meta: { title: 'パスワード再設定', requiresAuth: false } },
  { path: '/login', name: 'login', component: () => import('@/views/Login.vue'), meta:{ title:'Login', requiresAuth:false } },
  { path: '/home', name: 'home', component: () => import('@/views/Home.vue'), meta:{ title:'Home', requiresAuth:false } },
]

export const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior(){ return { top: 0 } },
})

router.afterEach((to) => {
  if (to.meta?.title) document.title = to.meta.title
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
