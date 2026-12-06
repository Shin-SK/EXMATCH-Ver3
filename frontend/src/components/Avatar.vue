<!-- src/components/Avatar.vue -->
<script setup>
import { computed, ref, watch } from 'vue'
import { IconCrown } from '@tabler/icons-vue'

const VALID_TIERS = new Set(['none', 'navy', 'coral', 'gold'])

const props = defineProps({
  src:      { type: String, default: '' },
  alt:      { type: String, default: '' },
  to:       { type: [String, Object], default: '' },
  fallback: { type: String, default: '/img/user-unset.webp' },

  /* 表示モード：
     - fixed … 幅×高さ = size の正方形（従来の「アイコン」）
     - block … 幅100%・高さは aspect-ratio で決定（カード内フルワイド）
  */
  mode:      { type: String, default: 'fixed' },
  size:      { type: [Number, String], default: 48 },
  ratio:     { type: [Number, String], default: 1 },
  fit:       { type: String, default: 'cover' },
  position:  { type: String, default: 'center top' },
  radius:    { type: String, default: 'circle' },
  bg:        { type: String, default: 'var(--bg-subtle)' },
  eager:     { type: Boolean, default: false },
  trustTier: { type: String, default: '' },
})

const failed = ref(false)

watch(
  () => [props.src, props.fallback],
  () => {
    failed.value = false
  },
)

const normalizedTier = computed(() =>
  VALID_TIERS.has(props.trustTier) ? props.trustTier : '',
)

const hasTrustRing = computed(() => props.mode === 'fixed' && Boolean(normalizedTier.value))
const isGold = computed(() => normalizedTier.value === 'gold')

const numericSize = computed(() =>
  typeof props.size === 'number' ? props.size : parseInt(props.size, 10) || 48,
)

const sizePx = computed(() =>
  typeof props.size === 'number' ? `${props.size}px` : props.size,
)

function resizeCloudinaryUrl(url, size) {
  if (!url || !url.includes('cloudinary')) return url
  const numSize = typeof size === 'number' ? size : parseInt(size, 10) || 80
  const transform = `w_${numSize},h_${numSize},c_fill`

  if (/\/w_\d+,h_\d+(,c_\w+)?/.test(url)) {
    return url.replace(/\/w_\d+,h_\d+(,c_\w+)?\//, `/${transform}/`)
  }
  if (url.includes('/upload/')) {
    return url.replace('/upload/', `/upload/${transform}/`)
  }
  return url
}

const imgSrc = computed(() => {
  if (failed.value) return props.fallback
  const baseUrl = props.src || props.fallback
  if (props.mode === 'fixed' && props.size) {
    return resizeCloudinaryUrl(baseUrl, props.size)
  }
  return baseUrl
})

const radiusCss = computed(() => {
  const r = props.radius
  return r === 'circle' ? 'var(--radius-pill)' : r === 'rounded' ? 'var(--radius-md)' : '0'
})

const wrapperStyle = computed(() => {
  const style = { borderRadius: radiusCss.value }
  if (!hasTrustRing.value) {
    style.overflow = 'hidden'
    style.background = props.bg
  }
  if (props.mode === 'fixed') {
    style.width = sizePx.value
    style.height = sizePx.value
    style.display = 'inline-flex'
  } else {
    style.width = '100%'
    const ar = typeof props.ratio === 'string' && props.ratio.includes('/')
      ? props.ratio
      : Number(props.ratio) || 1
    style.aspectRatio = ar
    style.display = 'block'
  }
  return style
})

const innerStyle = computed(() => ({
  borderRadius: radiusCss.value,
  background: props.bg,
}))

const imgStyle = computed(() => ({
  width: '100%',
  height: '100%',
  objectFit: props.fit,
  objectPosition: props.position,
  display: 'block',
}))

function onError(e) {
  if (failed.value) return
  failed.value = true
  e.target.onerror = null
  e.target.src = props.fallback
}
</script>

<template>
  <component
    :is="to ? 'router-link' : 'div'"
    :to="to"
    class="avatar-wrap"
    :class="hasTrustRing ? `avatar-ring avatar-ring--${normalizedTier}` : ''"
    :style="wrapperStyle"
  >
    <span v-if="hasTrustRing" class="avatar-ring__inner" :style="innerStyle">
      <img
        :src="imgSrc"
        :alt="alt"
        :style="imgStyle"
        :loading="eager ? 'eager' : 'lazy'"
        draggable="false"
        @error="onError"
      />
    </span>
    <img
      v-else
      :src="imgSrc"
      :alt="alt"
      :style="imgStyle"
      :loading="eager ? 'eager' : 'lazy'"
      draggable="false"
      @error="onError"
    />

    <span
      v-if="hasTrustRing && isGold && numericSize >= 36"
      class="avatar-gold-seal"
      :class="{ 'avatar-gold-seal--lg': numericSize >= 72 }"
      title="フル確認済"
      aria-label="フル確認済"
    >
      <IconCrown :size="numericSize >= 72 ? 13 : numericSize >= 56 ? 12 : 10" :stroke-width="2.2" aria-hidden="true" />
    </span>
  </component>
</template>

<style scoped>
.avatar-wrap {
  position: relative;
  line-height: 0;
  flex-shrink: 0;
  box-sizing: border-box;
}

.avatar-ring {
  padding: 2px;
  align-items: stretch;
  justify-content: stretch;
}

.avatar-ring--none {
  padding: 1px;
  background: var(--trust-none-ring);
}

.avatar-ring--navy {
  padding: 2px;
  background: var(--trust-navy-ring);
}

.avatar-ring--coral {
  padding: 2px;
  background: var(--trust-coral-ring);
}

.avatar-ring--gold {
  padding: 2.5px;
  background: var(--trust-gold-ring);
  box-shadow: var(--trust-gold-glow);
}

.avatar-ring__inner {
  width: 100%;
  height: 100%;
  overflow: hidden;
  display: block;
  box-shadow: 0 0 0 1.5px var(--bg-surface);
}

.avatar-gold-seal {
  position: absolute;
  right: -2px;
  bottom: -2px;
  width: 18px;
  height: 18px;
  border-radius: var(--radius-pill);
  background: var(--trust-gold-soft);
  border: 1.5px solid var(--trust-gold-border);
  color: var(--trust-gold-text);
  box-shadow: var(--shadow-card);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  pointer-events: none;
}

.avatar-gold-seal--lg {
  right: 0;
  bottom: 0;
  width: 24px;
  height: 24px;
}
</style>
