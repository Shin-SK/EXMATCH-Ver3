<!-- src/components/ImageCropModal.vue
     画像アップロード前の編集シート: crop / zoom / rotate
     BottomSheet（430pxシェル・a11y準拠）＋ vue-advanced-cropper -->
<script setup>
import { computed, onUnmounted, ref, watch } from 'vue'
import { Cropper } from 'vue-advanced-cropper'
import 'vue-advanced-cropper/dist/style.css'
import {
  IconRotate2,
  IconRotateClockwise2,
  IconZoomIn,
  IconZoomOut,
} from '@tabler/icons-vue'
import BottomSheet from '@/components/BottomSheet.vue'

const props = defineProps({
  show: { type: Boolean, default: false },
  file: { type: [File, null], default: null },
  title: { type: String, default: '画像を編集' },
  aspectRatio: { type: [Number, null], default: 1 },
  confirmLabel: { type: String, default: 'この画像を使う' },
})

const emit = defineEmits(['confirm', 'cancel'])

const cropperRef = ref(null)
const imageUrl = ref('')
const rotation = ref(0)
const processing = ref(false)

const isOpen = computed({
  get: () => props.show,
  set: (v) => {
    if (!v) emit('cancel')
  },
})

const stencilProps = computed(() =>
  props.aspectRatio ? { aspectRatio: props.aspectRatio } : {}
)

watch(
  () => props.file,
  (f) => {
    if (imageUrl.value) URL.revokeObjectURL(imageUrl.value)
    rotation.value = 0
    imageUrl.value = f ? URL.createObjectURL(f) : ''
  },
  { immediate: true }
)

onUnmounted(() => {
  if (imageUrl.value) URL.revokeObjectURL(imageUrl.value)
})

function rotate(deg) {
  rotation.value = (rotation.value + deg) % 360
  cropperRef.value?.rotate(deg)
}

function zoomIn() {
  cropperRef.value?.zoom(1.2)
}

function zoomOut() {
  cropperRef.value?.zoom(0.8)
}

async function handleConfirm() {
  if (processing.value || !cropperRef.value) return
  const result = cropperRef.value.getResult()
  const canvas = result?.canvas
  if (!canvas) return

  processing.value = true
  try {
    const MAX = 1600
    let w = canvas.width
    let h = canvas.height
    if (w > MAX || h > MAX) {
      const ratio = Math.min(MAX / w, MAX / h)
      w = Math.round(w * ratio)
      h = Math.round(h * ratio)
    }

    const out = document.createElement('canvas')
    out.width = w
    out.height = h
    const ctx = out.getContext('2d')
    ctx.drawImage(canvas, 0, 0, w, h)

    const blob = await new Promise((resolve) =>
      out.toBlob(resolve, 'image/jpeg', 0.85)
    )
    if (!blob) return

    const baseName = (props.file?.name || 'photo.jpg').replace(/\.[^.]+$/, '')
    const file = new File([blob], `${baseName}.jpg`, { type: 'image/jpeg' })
    emit('confirm', file)
  } finally {
    processing.value = false
  }
}

function cancel() {
  if (processing.value) return
  emit('cancel')
}
</script>

<template>
  <BottomSheet
    v-model="isOpen"
    :title="props.title"
    max-height="92dvh"
    :close-on-backdrop="!processing"
    :close-on-esc="!processing"
    elevated
    no-padding
  >
    <div class="crop-stage">
      <Cropper
        v-if="imageUrl"
        ref="cropperRef"
        :src="imageUrl"
        :stencil-props="stencilProps"
        class="cropper"
      />
    </div>

    <div class="crop-controls" role="group" aria-label="画像調整">
      <button type="button" class="crop-tool-btn" :disabled="processing" @click="rotate(-90)">
        <IconRotate2 :size="18" :stroke-width="1.75" aria-hidden="true" />
        <span>左回転</span>
      </button>
      <button type="button" class="crop-tool-btn" :disabled="processing" @click="rotate(90)">
        <IconRotateClockwise2 :size="18" :stroke-width="1.75" aria-hidden="true" />
        <span>右回転</span>
      </button>
      <button type="button" class="crop-tool-btn" :disabled="processing" @click="zoomOut">
        <IconZoomOut :size="18" :stroke-width="1.75" aria-hidden="true" />
        <span>縮小</span>
      </button>
      <button type="button" class="crop-tool-btn" :disabled="processing" @click="zoomIn">
        <IconZoomIn :size="18" :stroke-width="1.75" aria-hidden="true" />
        <span>拡大</span>
      </button>
    </div>

    <template #footer>
      <div class="crop-actions">
        <button
          type="button"
          class="crop-action-btn crop-action-btn--secondary"
          :disabled="processing"
          @click="cancel"
        >
          キャンセル
        </button>
        <button
          type="button"
          class="crop-action-btn crop-action-btn--primary"
          :disabled="processing || !imageUrl"
          @click="handleConfirm"
        >
          {{ processing ? '処理中…' : props.confirmLabel }}
        </button>
      </div>
    </template>
  </BottomSheet>
</template>

<style scoped>
.crop-stage {
  background: var(--bg-subtle);
  padding: var(--space-3);
}

.cropper {
  width: 100%;
  height: 52dvh;
  max-height: 360px;
  min-height: 220px;
  border-radius: var(--radius-md);
  overflow: hidden;
  background: var(--bg-backdrop);
}

.crop-controls {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: var(--space-2);
  padding: var(--space-3) var(--space-4) var(--space-4);
}

.crop-tool-btn {
  min-height: var(--tap-min);
  padding: var(--space-2) var(--space-1);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  background: var(--bg-surface);
  color: var(--text-primary);
  font-size: var(--text-sm);
  font-weight: 500;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: var(--space-1);
  user-select: none;
  transition: background-color var(--dur-fast) var(--ease-standard),
              border-color var(--dur-fast) var(--ease-standard);
}

.crop-tool-btn:hover:not(:disabled) {
  background: var(--bg-subtle);
  border-color: var(--border-strong);
}

.crop-tool-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.crop-actions {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1.4fr);
  gap: var(--space-2);
}

.crop-action-btn {
  min-height: var(--cta-h);
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius-pill);
  font-size: var(--text-md);
  font-weight: 600;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  user-select: none;
  transition: background-color var(--dur-fast) var(--ease-standard),
              border-color var(--dur-fast) var(--ease-standard),
              opacity var(--dur-fast) var(--ease-standard);
}

.crop-action-btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.crop-action-btn--secondary {
  background: var(--bg-surface);
  color: var(--text-primary);
  border: 1px solid var(--border-default);
}

.crop-action-btn--secondary:hover:not(:disabled) {
  background: var(--bg-subtle);
}

.crop-action-btn--primary {
  background: var(--brand-primary);
  color: var(--text-inverse);
}

.crop-action-btn--primary:hover:not(:disabled) {
  background: var(--brand-primary-hover);
}
</style>
