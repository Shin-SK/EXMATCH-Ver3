<script setup>
import FooterNav from '@/components/FooterNav.vue'
import { useAuth } from '@/stores/useAuth'

const auth = useAuth()
</script>

<template>
  <div class="app-shell bg-light-subtle" :class="{ 'guest-shell': !auth.isAuthed }">
    <main class="main-scroll">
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
