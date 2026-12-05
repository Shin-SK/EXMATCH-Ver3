<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { IconX } from '@tabler/icons-vue'

const FOCUSABLE_SELECTOR = [
  'a[href]',
  'button:not(:disabled)',
  'input:not(:disabled)',
  'select:not(:disabled)',
  'textarea:not(:disabled)',
  '[tabindex]:not([tabindex="-1"])',
].join(', ')

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  side: {
    type: String,
    default: 'right',
    validator: (v) => ['left', 'right'].includes(v),
  },
  width: { type: String, default: 'min(84%, 340px)' },
  title: { type: String, default: '' },
  ariaLabel: { type: String, default: '' },
  closeLabel: { type: String, default: '閉じる' },
})
const emit = defineEmits(['update:modelValue', 'close'])

const panelRef = ref(null)
const closeButtonRef = ref(null)
let triggerEl = null
let lockHeld = false

const open = computed({
  get: () => props.modelValue,
  set: (v) => {
    emit('update:modelValue', v)
    if (!v) emit('close')
  },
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

function close() {
  open.value = false
}

function onKeydown(e) {
  if (!open.value) return
  if (e.key === 'Escape') {
    e.stopPropagation()
    close()
    return
  }
  if (e.key !== 'Tab' || !panelRef.value) return
  const focusables = panelRef.value.querySelectorAll(FOCUSABLE_SELECTOR)
  if (!focusables.length) {
    e.preventDefault()
    return
  }
  const first = focusables[0]
  const last = focusables[focusables.length - 1]
  if (e.shiftKey && (document.activeElement === first || document.activeElement === panelRef.value)) {
    e.preventDefault()
    last.focus()
  } else if (!e.shiftKey && document.activeElement === last) {
    e.preventDefault()
    first.focus()
  }
}

watch(
  open,
  async (isOpen, prevOpen) => {
    if (isOpen) {
      if (typeof document !== 'undefined') {
        triggerEl = document.activeElement instanceof HTMLElement ? document.activeElement : null
      }
      lockScroll()
      await nextTick()
      if (!open.value) return
      if (closeButtonRef.value) {
        closeButtonRef.value.focus()
      } else {
        const first = panelRef.value?.querySelector(FOCUSABLE_SELECTOR)
        ;(first || panelRef.value)?.focus()
      }
    } else if (prevOpen) {
      unlockScroll()
      const restoreTarget = triggerEl
      triggerEl = null
      await nextTick()
      if (open.value) return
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
    <Transition name="so-fade">
      <div v-if="open" class="so__overlay" aria-hidden="true" @click="close" />
    </Transition>

    <div class="so__frame" :class="{ 'is-open': open }">
      <Transition :name="props.side === 'left' ? 'so-slide-left' : 'so-slide-right'">
        <aside
          v-if="open"
          ref="panelRef"
          class="so__panel"
          :class="props.side === 'left' ? 'so__panel--left' : 'so__panel--right'"
          role="dialog"
          aria-modal="true"
          :aria-label="props.ariaLabel || props.title || 'メニュー'"
          tabindex="-1"
          :style="{ width: props.width }"
          @keydown="onKeydown"
        >
          <header class="so__head">
            <h2 v-if="props.title" class="so__title">{{ props.title }}</h2>
            <span v-else aria-hidden="true" />
            <button
              ref="closeButtonRef"
              type="button"
              class="so__close"
              :aria-label="props.closeLabel"
              @click="close"
            >
              <IconX :size="20" :stroke-width="1.75" aria-hidden="true" />
            </button>
          </header>
          <div class="so__body">
            <slot />
          </div>
        </aside>
      </Transition>
    </div>
  </Teleport>
</template>

<style scoped>
.so__overlay {
  position: fixed;
  inset: 0;
  z-index: var(--z-drawer-backdrop);
  background: var(--bg-overlay);
}

.so__frame {
  position: fixed;
  top: 0;
  bottom: 0;
  left: 50%;
  transform: translateX(-50%);
  width: 100%;
  max-width: var(--shell-max-w);
  z-index: var(--z-drawer);
  overflow: hidden;
  pointer-events: none;
}

.so__panel {
  position: absolute;
  top: 0;
  bottom: 0;
  max-width: 100%;
  height: 100%;
  background: var(--bg-surface);
  color: var(--text-primary);
  box-shadow: var(--shadow-floating);
  display: flex;
  flex-direction: column;
  padding-top: var(--safe-top);
  padding-bottom: var(--safe-bottom);
  pointer-events: auto;
  outline: none;
}

.so__panel--left {
  left: 0;
}

.so__panel--right {
  right: 0;
}

.so__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2);
  min-height: var(--header-h);
  padding: var(--space-2) var(--space-2) var(--space-2) var(--space-4);
  border-bottom: 1px solid var(--border-subtle);
  flex-shrink: 0;
}

.so__title {
  margin: 0;
  font-size: var(--text-lg);
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1.4;
}

.so__close {
  width: var(--tap-min);
  height: var(--tap-min);
  border-radius: var(--radius-pill);
  color: var(--text-secondary);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  transition: background-color var(--dur-fast) var(--ease-standard),
              color var(--dur-fast) var(--ease-standard);
}

.so__close:hover {
  background: var(--bg-subtle);
  color: var(--text-primary);
}

.so__body {
  flex: 1 1 auto;
  min-height: 0;
  padding: var(--space-4);
  overflow-y: auto;
  overscroll-behavior: contain;
}

/* overlay */
.so-fade-enter-active,
.so-fade-leave-active {
  transition: opacity var(--dur-base) var(--ease-standard);
}
.so-fade-enter-from,
.so-fade-leave-to {
  opacity: 0;
}

/* slide */
.so-slide-right-enter-active,
.so-slide-right-leave-active,
.so-slide-left-enter-active,
.so-slide-left-leave-active {
  transition: transform var(--dur-sheet) var(--ease-standard);
  will-change: transform;
}
.so-slide-right-enter-from,
.so-slide-right-leave-to {
  transform: translateX(100%);
}
.so-slide-left-enter-from,
.so-slide-left-leave-to {
  transform: translateX(-100%);
}

@media (prefers-reduced-motion: reduce) {
  .so-fade-enter-active,
  .so-fade-leave-active,
  .so-slide-right-enter-active,
  .so-slide-right-leave-active,
  .so-slide-left-enter-active,
  .so-slide-left-leave-active {
    transition: none;
  }
}
</style>
