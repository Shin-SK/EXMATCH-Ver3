<!-- src/components/Avatar.vue -->
<script setup>
import { computed, ref, watch } from 'vue'

const props = defineProps({
  src:      { type: String, default: '' },
  alt:      { type: String, default: '' },
  to:       { type: [String, Object], default: '' },
  fallback: { type: String, default: '/img/user-unset.webp' },

  /* 表示モード：
     - fixed … 幅×高さ = size の正方形（従来の「アイコン」）
     - block … 幅100%・高さは aspect-ratio で決定（カード内フルワイド）
  */
  mode:     { type: String, default: 'fixed' },
  size:     { type: [Number, String], default: 48 },
  ratio:    { type: [Number, String], default: 1 },
  fit:      { type: String, default: 'cover' },
  position: { type: String, default: 'center top' },
  radius:   { type: String, default: 'circle' },
  bg:       { type: String, default: 'var(--bg-subtle)' },
  eager:    { type: Boolean, default: false },
})

const failed = ref(false)

watch(
  () => [props.src, props.fallback],
  () => {
    failed.value = false
  }
)

const sizePx = computed(() =>
  typeof props.size === 'number' ? `${props.size}px` : props.size
)

// Cloudinary URL のサイズパラメータを変換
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

const wrapperStyle = computed(() => {
  const style = { overflow: 'hidden', background: props.bg }
  const r = props.radius
  style.borderRadius =
    r === 'circle' ? 'var(--radius-pill)' : r === 'rounded' ? 'var(--radius-md)' : '0'

  if (props.mode === 'fixed') {
    style.width = sizePx.value
    style.height = sizePx.value
    style.display = 'inline-block'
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
  <component :is="to ? 'router-link' : 'div'" :to="to" class="avatar-wrap" :style="wrapperStyle">
    <img
      :src="imgSrc"
      :alt="alt"
      :style="imgStyle"
      :loading="eager ? 'eager' : 'lazy'"
      draggable="false"
      @error="onError"
    />
  </component>
</template>

<style scoped>
.avatar-wrap {
  line-height: 0;
  flex-shrink: 0;
}
</style>
