// vite.config.js
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { VitePWA } from 'vite-plugin-pwa'
import { fileURLToPath, URL } from 'node:url'

export default defineConfig({
  plugins: [
    vue(),
    VitePWA({
      devOptions: { enabled: false },
      registerType: 'autoUpdate',
      includeAssets: ['/favicon.svg', '/apple-touch-icon.png', '/192x192.png', '/512x512.png'],
      workbox: {
        navigateFallbackDenylist: [/^\/(api|admin|accounts|payments|static|media)/],
      },
      manifest: {
        name: 'EXMATCH｜真剣婚活マッチング',
        short_name: 'EXMATCH',
        description: '20代後半〜30代の真剣婚活向け。LCIQ相性診断と本人確認で安心できる出会いを。',
        lang: 'ja',
        start_url: '/',
        scope: '/',
        display: 'standalone',
        orientation: 'portrait',
        theme_color: '#FFFFFF',
        background_color: '#FFFFFF',
        icons: [
          { src: '/192x192.png', sizes: '192x192', type: 'image/png', purpose: 'any maskable' },
          { src: '/512x512.png', sizes: '512x512', type: 'image/png', purpose: 'any maskable' },
        ],
      },
    }),
  ],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
      'bootstrap': fileURLToPath(new URL('./node_modules/bootstrap', import.meta.url)),
    },
  },
  css: {
    devSourcemap: true,
    preprocessorOptions: {
      scss: {
        sourceMap: true,
        // node_modules（bootstrap等）由来の警告を抑制
        quietDeps: true,
        // deprecation warning を種類ごと黙らせる
        silenceDeprecations: ['import', 'global-builtin', 'color-functions', 'if-function'],
      },
    },
  },
})
