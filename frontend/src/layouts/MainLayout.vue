<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import FooterNav from '@/components/FooterNav.vue'
import { useAuth } from '@/stores/useAuth'

const FOCUS_ROUTES = new Set([
  'onboarding',
  'onboarding-required',
  'profile-edit',
  'plan-checkout',
  'chat-room',
])

const auth = useAuth()
const route = useRoute()
const mainScroll = ref(null)

const isFocusRoute = computed(() => FOCUS_ROUTES.has(String(route.name || '')))
const showFooter = computed(() => auth.isAuthed && !isFocusRoute.value)

watch(() => route.path, () => {
  if (mainScroll.value) mainScroll.value.scrollTop = 0
})
</script>

<template>
  <div class="app-backdrop">
    <div
      class="app-shell"
      :class="{
        'guest-shell': !auth.isAuthed,
        'shell-no-footer': !showFooter,
      }"
    >
      <main ref="mainScroll" class="main-scroll">
        <div class="container app-container">
          <router-view />
        </div>
      </main>
      <FooterNav v-if="showFooter" />
    </div>
  </div>
</template>
