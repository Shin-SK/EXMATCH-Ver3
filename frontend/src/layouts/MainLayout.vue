<script setup>
import { ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import FooterNav from '@/components/FooterNav.vue'
import { useAuth } from '@/stores/useAuth'

const auth = useAuth()
const route = useRoute()
const mainScroll = ref(null)

watch(() => route.path, () => {
  if (mainScroll.value) mainScroll.value.scrollTop = 0
})
</script>

<template>
  <div class="app-shell bg-light-subtle" :class="{ 'guest-shell': !auth.isAuthed }">
    <main ref="mainScroll" class="main-scroll">
      <div class="container">
        <router-view />
      </div>
    </main>
    <FooterNav v-if="auth.isAuthed" />
  </div>
</template>

<style scoped>
.guest-shell { --footer-h: 0px; }
</style>
