<script setup>
import { computed, nextTick, onBeforeUnmount, ref, useSlots, watch } from 'vue'
import { IconX } from '@tabler/icons-vue'

const FOCUSABLE_SELECTOR = [
  'a[href]',
  'button:not(:disabled)',
  'input:not(:disabled)',
  'select:not(:disabled)',
  'textarea:not(:disabled)',
  '[tabindex]:not([tabindex="-1"])',
].join(', ')

let idCounter = 0

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  title: { type: String, default: '' },
  ariaLabel: { type: String, default: '' },
  closeLabel: { type: String, default: '閉じる' },
  closeOnBackdrop: { type: Boolean, default: true },
  closeOnEsc: { type: Boolean, default: true },
  showClose: { type: Boolean, default: true },
  showHandle: { type: Boolean, default: true },
  maxHeight: { type: String, default: '85dvh' },
  noPadding: { type: Boolean, default: false },
  elevated: { type: Boolean, default: false },
})

const emit = defineEmits(['update:modelValue', 'close', 'opened'])

const slots = useSlots()
const titleId = `bottom-sheet-title-${++idCounter}`
const sheetRef = ref(null)
const dragOffset = ref(0)
const isDragging = ref(false)
let dragStartY = 0
let triggerEl = null
let lockHeld = false

const SWIPE_CLOSE_THRESHOLD = 80

const panelStyle = computed(() => {
  const style = { maxHeight: props.maxHeight }
  if (dragOffset.value > 0) {
    style.transform = `translateY(${dragOffset.value}px)`
  }
  return style
})

function onHandleTouchStart(event) {
  if (!props.closeOnBackdrop) return
  const touch = event.touches?.[0]
  if (!touch) return
  dragStartY = touch.clientY
  dragOffset.value = 0
  isDragging.value = true
}

function onHandleTouchMove(event) {
  if (!isDragging.value) return
  const touch = event.touches?.[0]
  if (!touch) return
  const delta = touch.clientY - dragStartY
  dragOffset.value = delta > 0 ? delta : 0
}

function onHandleTouchEnd() {
  if (!isDragging.value) return
  const shouldClose = dragOffset.value >= SWIPE_CLOSE_THRESHOLD
  isDragging.value = false
  dragOffset.value = 0
  if (shouldClose) {
    requestClose()
  }
}

const isOpen = computed({
  get: () => props.modelValue,
  set: (v) => {
    emit('update:modelValue', v)
    if (!v) emit('close')
  },
})

const hasHeader = computed(() => Boolean(props.title || slots.header || props.showClose))
const hasFooter = computed(() => Boolean(slots.footer))
const computedAriaLabel = computed(() => {
  if (props.title) return undefined
  return props.ariaLabel || 'ダイアログ'
})

function lockScroll() {
  if (lockHeld || typeof document === 'undefined') return
  const count = Number(document.body.dataset.scrollLockCount || 0)
  if (count === 0) {
    document.body.dataset.scrollLockPrevOverflow = document.body.style.overflow || ''
    document.body.style.overflow = 'hidden'
  }
  document.body.dataset.scrollLockCount = String(count + 1)
  lockHeld = true
}

function unlockScroll() {
  if (!lockHeld || typeof document === 'undefined') return
  const count = Math.max(0, Number(document.body.dataset.scrollLockCount || 0) - 1)
  if (count === 0) {
    document.body.style.overflow = document.body.dataset.scrollLockPrevOverflow || ''
    delete document.body.dataset.scrollLockCount
    delete document.body.dataset.scrollLockPrevOverflow
  } else {
    document.body.dataset.scrollLockCount = String(count)
  }
  lockHeld = false
}

function requestClose() {
  if (!isOpen.value) return
  isOpen.value = false
}

function onBackdropClick() {
  if (props.closeOnBackdrop) requestClose()
}

function onKeydown(event) {
  if (!isOpen.value) return

  if (event.key === 'Escape' && props.closeOnEsc) {
    event.stopPropagation()
    requestClose()
    return
  }

  if (event.key === 'Tab' && sheetRef.value) {
    const focusables = sheetRef.value.querySelectorAll(FOCUSABLE_SELECTOR)
    if (!focusables.length) {
      event.preventDefault()
      return
    }
    const first = focusables[0]
    const last = focusables[focusables.length - 1]
    if (event.shiftKey && (document.activeElement === first || document.activeElement === sheetRef.value)) {
      event.preventDefault()
      last.focus()
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault()
      first.focus()
    }
  }
}

watch(
  isOpen,
  async (open, prevOpen) => {
    if (open) {
      if (typeof document !== 'undefined') {
        triggerEl = document.activeElement instanceof HTMLElement ? document.activeElement : null
      }
      lockScroll()
      await nextTick()
      if (!isOpen.value) return
      sheetRef.value?.focus({ preventScroll: true })
      emit('opened')
    } else if (prevOpen) {
      isDragging.value = false
      dragOffset.value = 0
      unlockScroll()
      const restoreTarget = triggerEl
      triggerEl = null
      await nextTick()
      if (isOpen.value) return
      if (restoreTarget && document.contains(restoreTarget)) {
        restoreTarget.focus()
      }
    }
  },
  { immediate: true },
)

onBeforeUnmount(() => {
  unlockScroll()
})
</script>

<template>
  <Teleport to="body">
    <Transition name="bs-sheet">
      <div
        v-if="isOpen"
        class="bs-backdrop"
        :class="{ 'is-elevated': props.elevated }"
        @click.self="onBackdropClick"
      >
        <div
          ref="sheetRef"
          class="bs-panel"
          :class="{ 'is-dragging': isDragging }"
          role="dialog"
          aria-modal="true"
          :aria-labelledby="props.title ? titleId : undefined"
          :aria-label="computedAriaLabel"
          tabindex="-1"
          :style="panelStyle"
          @keydown="onKeydown"
        >
          <div
            v-if="props.showHandle"
            class="bs-handle-wrap"
            aria-hidden="true"
            @touchstart.passive="onHandleTouchStart"
            @touchmove.prevent="onHandleTouchMove"
            @touchend="onHandleTouchEnd"
            @touchcancel="onHandleTouchEnd"
          >
            <span class="bs-handle" />
          </div>

          <header v-if="hasHeader" class="bs-header">
            <div class="bs-header-main">
              <slot name="header">
                <h2 v-if="props.title" :id="titleId" class="bs-title">{{ props.title }}</h2>
              </slot>
            </div>
            <button
              v-if="props.showClose"
              type="button"
              class="bs-close"
              :aria-label="props.closeLabel"
              @click="requestClose"
            >
              <IconX :size="20" :stroke-width="1.75" aria-hidden="true" />
            </button>
          </header>

          <div
            class="bs-body"
            :class="{
              'is-flush': props.noPadding,
              'has-footer': hasFooter,
            }"
          >
            <slot />
          </div>

          <footer v-if="hasFooter" class="bs-footer">
            <slot name="footer" />
          </footer>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.bs-backdrop {
  position: fixed;
  inset: 0;
  z-index: var(--z-sheet-backdrop);
  background: var(--bg-overlay);
  display: flex;
  flex-direction: column;
  justify-content: flex-end;
  align-items: center;
}

.bs-backdrop.is-elevated {
  z-index: var(--z-modal);
}

.bs-panel {
  position: relative;
  width: 100%;
  max-width: var(--shell-max-w);
  max-height: 85vh;
  max-height: 85dvh;
  background: var(--bg-surface);
  color: var(--text-primary);
  border-radius: var(--radius-sheet) var(--radius-sheet) 0 0;
  box-shadow: var(--shadow-sheet);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  outline: none;
  transition: transform var(--dur-fast) var(--ease-standard);
}

.bs-panel.is-dragging {
  transition: none;
}

.bs-handle-wrap {
  display: flex;
  justify-content: center;
  padding: var(--space-3) 0 var(--space-2);
  flex-shrink: 0;
  touch-action: none;
  cursor: grab;
}

.bs-handle {
  width: 36px;
  height: 4px;
  border-radius: var(--radius-pill);
  background: var(--border-strong);
}

.bs-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2);
  padding: var(--space-2) var(--space-2) var(--space-3) var(--space-4);
  border-bottom: 1px solid var(--border-subtle);
  flex-shrink: 0;
}

.bs-header-main {
  flex: 1 1 auto;
  min-width: 0;
}

.bs-title {
  margin: 0;
  font-size: var(--text-lg);
  font-weight: 700;
  line-height: 1.4;
  color: var(--text-primary);
}

.bs-close {
  width: var(--tap-min);
  height: var(--tap-min);
  border-radius: var(--radius-pill);
  color: var(--text-secondary);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  user-select: none;
  transition: background-color var(--dur-fast) var(--ease-standard),
              color var(--dur-fast) var(--ease-standard);
}

.bs-close:hover {
  background: var(--bg-subtle);
  color: var(--text-primary);
}

.bs-body {
  flex: 1 1 auto;
  min-height: 0;
  overflow-y: auto;
  overscroll-behavior: contain;
  -webkit-overflow-scrolling: touch;
  padding: var(--space-4);
  padding-bottom: calc(var(--space-4) + var(--safe-bottom));
}

.bs-body.has-footer {
  padding-bottom: var(--space-4);
}

.bs-body.is-flush {
  padding: 0;
}

.bs-footer {
  flex-shrink: 0;
  padding: var(--space-3) var(--space-4) calc(var(--space-4) + var(--safe-bottom));
  border-top: 1px solid var(--border-subtle);
  background: var(--bg-surface);
}

/* Transition */
.bs-sheet-enter-active,
.bs-sheet-leave-active {
  transition: opacity var(--dur-sheet) var(--ease-standard);
}

.bs-sheet-enter-active .bs-panel,
.bs-sheet-leave-active .bs-panel {
  transition: transform var(--dur-sheet) var(--ease-standard);
  will-change: transform;
}

.bs-sheet-enter-from,
.bs-sheet-leave-to {
  opacity: 0;
}

.bs-sheet-enter-from .bs-panel,
.bs-sheet-leave-to .bs-panel {
  transform: translateY(100%);
}

@media (prefers-reduced-motion: reduce) {
  .bs-sheet-enter-active,
  .bs-sheet-leave-active,
  .bs-sheet-enter-active .bs-panel,
  .bs-sheet-leave-active .bs-panel {
    transition: none;
  }
}
</style>
