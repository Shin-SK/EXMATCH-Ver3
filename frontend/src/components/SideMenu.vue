<script setup>
import { computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  IconBan,
  IconChevronRight,
  IconHome,
  IconLogout,
  IconMessages,
  IconSearch,
  IconSettings,
} from '@tabler/icons-vue'
import { useAuth } from '@/stores/useAuth'
import SlideOver from '@/components/SlideOver.vue'

const props = defineProps({ modelValue: { type: Boolean, default: false } })
const emit = defineEmits(['update:modelValue'])

const route = useRoute()
const router = useRouter()
const auth = useAuth()

const open = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
})

const menuItems = [
  { to: '/mypage', label: 'マイページ', icon: IconHome },
  { to: '/search', label: 'お相手を探す', icon: IconSearch },
  { to: '/chats', label: 'メッセージ', icon: IconMessages },
  { to: '/blocks', label: 'ブロックした相手', icon: IconBan },
  { to: '/profile/edit', label: 'プロフィール・設定', icon: IconSettings },
]

watch(() => route.fullPath, () => {
  open.value = false
})

async function doLogout() {
  try {
    await auth.logout()
  } catch {}
  open.value = false
  await router.replace('/home')
}
</script>

<template>
  <SlideOver v-model="open" side="left" width="min(84%, 340px)" title="メニュー">
    <div class="side-menu">
      <nav class="side-menu__list" aria-label="サブメニュー">
        <router-link
          v-for="item in menuItems"
          :key="item.to"
          :to="item.to"
          class="side-menu__item"
        >
          <span class="side-menu__lead">
            <component :is="item.icon" :size="20" :stroke-width="1.75" class="side-menu__icon" aria-hidden="true" />
            <span>{{ item.label }}</span>
          </span>
          <IconChevronRight :size="18" :stroke-width="1.75" class="side-menu__chevron" aria-hidden="true" />
        </router-link>
      </nav>

      <div class="side-menu__footer">
        <button type="button" class="side-menu__logout" @click="doLogout">
          <IconLogout :size="18" :stroke-width="1.75" aria-hidden="true" />
          <span>ログアウト</span>
        </button>
      </div>
    </div>
  </SlideOver>
</template>

<style scoped>
.side-menu {
  min-height: 100%;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: var(--space-6);
}

.side-menu__list {
  display: flex;
  flex-direction: column;
}

.side-menu__item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  min-height: var(--tap-min);
  padding: var(--space-3) var(--space-2);
  border-bottom: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
  color: var(--text-primary);
  font-size: var(--text-md);
  font-weight: 500;
  text-decoration: none;
  user-select: none;
  transition: background-color var(--dur-fast) var(--ease-standard),
              color var(--dur-fast) var(--ease-standard);
}

.side-menu__item:hover {
  background: var(--bg-subtle);
  color: var(--brand-primary);
}

.side-menu__item.router-link-exact-active {
  color: var(--brand-primary);
  font-weight: 600;
}

.side-menu__lead {
  display: inline-flex;
  align-items: center;
  gap: var(--space-3);
  min-width: 0;
}

.side-menu__icon {
  color: var(--text-secondary);
  flex-shrink: 0;
}

.side-menu__item.router-link-exact-active .side-menu__icon {
  color: var(--brand-primary);
}

.side-menu__chevron {
  color: var(--text-muted);
  flex-shrink: 0;
}

.side-menu__footer {
  padding-top: var(--space-4);
}

.side-menu__logout {
  width: 100%;
  min-height: var(--cta-h);
  padding: var(--space-3) var(--space-4);
  border: 1px solid var(--status-danger);
  border-radius: var(--radius-pill);
  background: transparent;
  color: var(--status-danger);
  font-size: var(--text-md);
  font-weight: 600;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-2);
  user-select: none;
  transition: background-color var(--dur-fast) var(--ease-standard),
              color var(--dur-fast) var(--ease-standard);
}

.side-menu__logout:hover {
  background: var(--status-danger-soft);
}
</style>
