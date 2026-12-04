<script setup>
import FooterNav from '@/components/FooterNav.vue'
</script>

<template>
  <div class="app-shell bg-light-subtle">
    <main class="main-scroll">
      <div class="container">
        <router-view />
      </div>
    </main>
    <FooterNav />
  </div>
</template>
