<!-- src/views/ChatRoom.vue -->
<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import dayjs from 'dayjs'
import 'dayjs/locale/ja'
import {
  IconAlertCircle,
  IconChevronLeft,
  IconHistory,
  IconLoader2,
  IconLock,
  IconMessages,
  IconSend,
  IconSparkles,
  IconX,
} from '@tabler/icons-vue'
import { api, fetchMessages, sendMessage } from '@/api'
import StateFeedback from '@/components/StateFeedback.vue'
import UnlockSheet from '@/components/UnlockSheet.vue'
import { useUnread } from '@/stores/useUnread'
import { useUser } from '@/stores/useUser'
import { shouldBlurProfilePhoto, useUnlockState } from '@/utils/unlockStage'

dayjs.locale('ja')

const route = useRoute()
const uid = ref(String(route.params.uid))
const unread = useUnread()
const userStore = useUser()
const unlockState = useUnlockState(() => userStore.me)

const loading = ref(true)
const err = ref('')
const msgs = ref([])
const after = ref(0)
const text = ref('')
const composing = ref(false)
const sending = ref(false)
const sendDenial = ref(null)
const sendDenialLoaded = ref(false)
const hasOlder = ref(false)
const loadingOlder = ref(false)
const chatBody = ref(null)
const composerInput = ref(null)
const unlockOpen = ref(false)

let activeRequest = null

const ERR_MAP = {
  IDENTITY_REQUIRED: '本人確認が承認されるとメッセージを送れます。',
  MATCH_REQUIRED: 'マッチ成立後にメッセージを送れます。',
  FIRST_MESSAGE_ONLY: '初回の1通のみ送信できます。スタンダードプランに加入すると継続してメッセージを送れます。',
  BLOCKED: 'このユーザーとはメッセージのやり取りができません。',
  NG_WORD: '不適切な表現が含まれているため送信できません。',
  TEXT_TOO_LONG: 'メッセージは2000文字以内にしてください。',
  REQUIRED_TEXT: 'メッセージ本文を入力してください。',
}

// 簡易可変ポーリング（setTimeout 連鎖）
const BASE_INTERVAL = 4000
const MAX_INTERVAL = 12000
let pollInterval = BASE_INTERVAL
let timer = null

const dstr = (ts) => dayjs(ts).format('YYYYMMDD')
const fmtDate = (ts) => dayjs(ts).format('YYYY/MM/DD (ddd)')
const fmtTime = (ts) => dayjs(ts).format('HH:mm')
const sameDay = (a, b) => dstr(a) === dstr(b)

const partnerAvatar = ref('/img/user-unset.webp')
const partnerName = ref('')
const partnerProfile = ref(null)

const isPartnerBlurred = computed(() =>
  shouldBlurProfilePhoto(partnerProfile.value, userStore.me),
)

const isIdentityLocked = computed(() =>
  sendDenial.value === 'IDENTITY_REQUIRED'
  || (!sendDenialLoaded.value && !sendDenial.value && Boolean(userStore.me) && !unlockState.value.isVerified),
)

const effectiveDenial = computed(() => {
  if (sendDenial.value) return sendDenial.value
  if (isIdentityLocked.value) return 'IDENTITY_REQUIRED'
  return null
})

const identityLockCopy = computed(() => {
  const step = unlockState.value.nextStep
  if (!unlockState.value.basicProfileComplete) {
    return {
      text: '基本プロフィール入力と本人確認を完了するとメッセージを送れます',
      cta: 'ステップを見る',
    }
  }
  if (step?.key === 'identify_pending') {
    return {
      text: '本人確認を審査中です（承認後に自動でメッセージを送れます）',
      cta: '状況を確認する',
    }
  }
  if (step?.key === 'identify_rejected') {
    return {
      text: '本人確認書類を再提出いただくとメッセージを送れます',
      cta: '書類を再提出する',
    }
  }
  return {
    text: '本人確認を完了するとメッセージを送れます',
    cta: '本人確認を進める',
  }
})

const canSend = computed(() =>
  Boolean(text.value.trim()) && !sending.value && !effectiveDenial.value,
)

async function loadPartner() {
  const partner = uid.value
  try {
    const { data } = await api.get(`profiles/${partner}/`)
    if (uid.value !== partner) return
    partnerProfile.value = data || null
    partnerAvatar.value = data?.profile_image_url || '/img/user-unset.webp'
    partnerName.value = data?.nickname || data?.username || ''
  } catch {
    // パートナー詳細取得失敗時もトーク自体は継続表示
  }
}

function scrollToBottom() {
  requestAnimationFrame(() => {
    const el = chatBody.value || document.getElementById('chat-body')
    if (el) el.scrollTop = el.scrollHeight
  })
}

function resizeComposer() {
  const el = composerInput.value
  if (!el) return
  el.style.height = 'auto'
  el.style.height = `${Math.min(el.scrollHeight, 120)}px`
}

function stopTimer() {
  if (timer) {
    clearTimeout(timer)
    timer = null
  }
}

function scheduleNext() {
  stopTimer()
  timer = setTimeout(async () => {
    timer = null
    if (document.hidden) return
    const hadNew = await loadNew()
    pollInterval = hadNew
      ? BASE_INTERVAL
      : Math.min(pollInterval + BASE_INTERVAL, MAX_INTERVAL)
    if (!document.hidden) scheduleNext()
  }, pollInterval)
}

function startTimer() {
  stopTimer()
  pollInterval = BASE_INTERVAL
  scheduleNext()
}

async function onVisibilityChange() {
  if (document.hidden) {
    stopTimer()
  } else if (!timer) {
    pollInterval = BASE_INTERVAL
    await loadNew()
    scheduleNext()
  }
}

async function loadNew() {
  const partner = uid.value
  if (activeRequest === partner) return false
  activeRequest = partner
  const cursor = after.value
  try {
    const { items: rows, send_denial, has_older } = await fetchMessages(partner, { after: cursor })
    if (partner !== uid.value) return false
    sendDenial.value = send_denial ?? null
    sendDenialLoaded.value = true
    if (!cursor) hasOlder.value = has_older
    const known = new Set(msgs.value.map((message) => message.id))
    const body = chatBody.value
    const nearBottom = !cursor || !body || body.scrollHeight - body.scrollTop - body.clientHeight < 80
    msgs.value.push(...rows.filter((message) => !known.has(message.id)))
    msgs.value.sort((a, b) => (Number(a.id) || Infinity) - (Number(b.id) || Infinity))
    if (!rows.length) return false
    after.value = rows.at(-1).id
    if (rows.some((message) => !message.is_mine)) {
      unread.readThread(Number(partner)).catch(() => {})
    }
    if (nearBottom) scrollToBottom()
    return true
  } catch {
    if (partner === uid.value && !msgs.value.length) {
      err.value = 'メッセージの読み込みに失敗しました。通信環境をご確認のうえ再試行してください。'
    }
    return false
  } finally {
    if (partner === uid.value) loading.value = false
    if (activeRequest === partner) activeRequest = null
  }
}

async function retryInitialLoad() {
  err.value = ''
  loading.value = true
  await loadNew()
}

async function loadOlder() {
  if (loadingOlder.value || !hasOlder.value) return
  const partner = uid.value
  const before = msgs.value[0]?.id
  if (!before) return
  loadingOlder.value = true
  err.value = ''
  try {
    const { items, has_older } = await fetchMessages(partner, { before })
    if (uid.value !== partner) return
    const body = chatBody.value
    const previousHeight = body ? body.scrollHeight : 0
    const previousTop = body ? body.scrollTop : 0
    msgs.value.unshift(...items)
    hasOlder.value = has_older
    await nextTick()
    if (body) {
      body.scrollTop = previousTop + body.scrollHeight - previousHeight
    }
  } catch {
    if (uid.value === partner) err.value = '過去のメッセージを読み込めませんでした。'
  } finally {
    if (uid.value === partner) loadingOlder.value = false
  }
}

async function doSend() {
  if (isIdentityLocked.value) {
    unlockOpen.value = true
    return
  }
  const body = text.value.trim()
  if (!body || sending.value || sendDenial.value) return
  const partner = uid.value
  sending.value = true
  err.value = ''

  // 楽観的更新：送信即時に仮表示
  const tempId = `tmp-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`
  const optimistic = {
    id: tempId,
    _tempId: tempId,
    text: body,
    is_mine: true,
    created_at: new Date().toISOString(),
    pending: true,
  }
  msgs.value.push(optimistic)
  text.value = ''
  await nextTick()
  resizeComposer()
  scrollToBottom()

  try {
    const real = await sendMessage(partner, body)
    if (uid.value !== partner) return
    const idx = msgs.value.findIndex((m) => m._tempId === tempId)
    if (idx >= 0) {
      msgs.value.splice(idx, 1, ...(msgs.value.some((m) => m.id === real.id) ? [] : [real]))
    }
    // 新着カーソルは取得結果だけで進め、送信と同時に届いた会話も取り込む。
    pollInterval = BASE_INTERVAL
  } catch (e) {
    if (uid.value !== partner) return
    const code = e?.detail_code || ''
    const idx = msgs.value.findIndex((m) => m._tempId === tempId)
    if (code === 'IDENTITY_REQUIRED') {
      if (idx >= 0) msgs.value.splice(idx, 1)
      sendDenial.value = code
      unlockOpen.value = true
      return
    }
    if (e?.status === 403) sendDenial.value = code
    if (!sendDenial.value && !text.value.trim()) {
      // NGワードや通信失敗で送信できなかった長文本文を入力欄へ復元
      if (idx >= 0) msgs.value.splice(idx, 1)
      text.value = body
      nextTick().then(resizeComposer)
    } else if (idx >= 0) {
      msgs.value[idx] = { ...msgs.value[idx], pending: false, failed: true }
    }
    err.value = ERR_MAP[code] || e?.message || '送信に失敗しました'
    console.error('[ChatRoom:send]', code || e)
  } finally {
    if (uid.value === partner) sending.value = false
  }
}

function onKeydown(e) {
  if (e.isComposing || composing.value) return
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    doSend()
  }
}

onMounted(async () => {
  await Promise.all([loadPartner(), loadNew()])
  unread.readThread(Number(uid.value)).catch((e) => {
    console.warn('[ChatRoom] initial readThread failed', uid.value, e?.response?.status, e?.response?.data || e)
  })
  startTimer()
  document.addEventListener('visibilitychange', onVisibilityChange)
})

onBeforeUnmount(() => {
  stopTimer()
  document.removeEventListener('visibilitychange', onVisibilityChange)
})

watch(() => route.params.uid, async (v) => {
  stopTimer()
  uid.value = String(v)
  msgs.value = []
  sendDenial.value = null
  sendDenialLoaded.value = false
  sending.value = false
  text.value = ''
  err.value = ''
  after.value = 0
  hasOlder.value = false
  loadingOlder.value = false
  loading.value = true
  partnerAvatar.value = '/img/user-unset.webp'
  partnerName.value = ''
  partnerProfile.value = null
  await Promise.all([loadPartner(), loadNew()])
  unread.readThread(Number(uid.value)).catch(() => {})
  startTimer()
})
</script>

<template>
  <div class="chat-room">
    <!-- スティッキーヘッダー -->
    <header class="chat-room__header">
      <router-link
        :to="{ name: 'chats' }"
        class="chat-room__back"
        aria-label="メッセージ一覧に戻る"
      >
        <IconChevronLeft :size="22" :stroke-width="2" aria-hidden="true" />
      </router-link>

      <router-link
        :to="{ name: 'user-detail', params: { uid } }"
        class="chat-room__partner"
      >
        <span class="chat-room__partner-avatar" :class="{ 'is-blurred': isPartnerBlurred }">
          <img :src="partnerAvatar" :alt="partnerName || 'お相手'" />
        </span>
        <span class="chat-room__partner-name">
          {{ partnerName || 'トーク' }}
        </span>
      </router-link>
    </header>

    <!-- メッセージ本文エリア -->
    <div id="chat-body" ref="chatBody" class="chat-room__body">
      <StateFeedback
        v-if="loading"
        state="loading"
        title="メッセージを読み込んでいます…"
      />

      <StateFeedback
        v-else-if="err && msgs.length === 0"
        state="error"
        title="読み込みに失敗しました"
        :message="err"
        @retry="retryInitialLoad"
      />

      <template v-else>
        <div v-if="err" class="chat-room__inline-error" role="alert">
          <IconAlertCircle :size="18" :stroke-width="1.75" aria-hidden="true" />
          <span class="chat-room__inline-error-text">{{ err }}</span>
          <button
            type="button"
            class="chat-room__inline-error-close"
            aria-label="エラー表示を閉じる"
            @click="err = ''"
          >
            <IconX :size="16" :stroke-width="2" aria-hidden="true" />
          </button>
        </div>

        <div v-if="hasOlder" class="chat-room__older-wrap">
          <button
            type="button"
            class="chat-room__older-btn"
            :disabled="loadingOlder"
            @click="loadOlder"
          >
            <IconLoader2
              v-if="loadingOlder"
              :size="16"
              :stroke-width="2"
              class="chat-spin"
              aria-hidden="true"
            />
            <IconHistory v-else :size="16" :stroke-width="1.75" aria-hidden="true" />
            <span>{{ loadingOlder ? '読み込み中…' : '過去のメッセージを表示' }}</span>
          </button>
        </div>

        <StateFeedback
          v-if="msgs.length === 0"
          state="empty"
          variant="compact"
          :icon="IconMessages"
          title="まだメッセージはありません"
          message="挨拶や共通点について、最初のメッセージを送ってみましょう。"
        />

        <ul v-else class="chat-msg-list">
          <template v-for="(m, i) in msgs" :key="m.id">
            <li
              v-if="i === 0 || !sameDay(msgs[i - 1].created_at, m.created_at)"
              :key="'sep-' + dstr(m.created_at)"
              class="chat-day-sep"
            >
              <span class="chat-day-sep__pill tabular-nums">{{ fmtDate(m.created_at) }}</span>
            </li>

            <li
              class="chat-msg"
              :class="[
                m.is_mine ? 'is-mine' : 'is-partner',
                { 'is-pending': m.pending, 'is-failed': m.failed },
              ]"
            >
              <span
                v-if="!m.is_mine"
                class="chat-msg__avatar"
                :class="{ 'is-blurred': isPartnerBlurred }"
              >
                <img :src="partnerAvatar" alt="" aria-hidden="true" />
              </span>

              <div class="chat-msg__bubble">
                <p class="chat-msg__text">{{ m.text }}</p>
              </div>

              <span class="chat-msg__meta tabular-nums">
                <template v-if="m.failed">送信失敗</template>
                <template v-else-if="m.pending">送信中…</template>
                <template v-else>{{ fmtTime(m.created_at) }}</template>
              </span>
            </li>
          </template>
        </ul>
      </template>
    </div>

    <!-- スティッキー下部コンポーザー / ロック案内 -->
    <footer class="chat-room__footer">
      <!-- 本人確認未完了時のプル型アンロック導線 -->
      <div v-if="effectiveDenial === 'IDENTITY_REQUIRED'" class="chat-lock-bar">
        <div class="chat-lock-bar__info">
          <span class="chat-lock-bar__icon" aria-hidden="true">
            <IconLock :size="18" :stroke-width="1.75" />
          </span>
          <p class="chat-lock-bar__text">
            {{ identityLockCopy.text }}
          </p>
        </div>
        <button
          type="button"
          class="chat-lock-bar__cta"
          @click="unlockOpen = true"
        >
          {{ identityLockCopy.cta }}
        </button>
      </div>

      <!-- 初回1通制限（プラン案内） -->
      <div v-else-if="effectiveDenial === 'FIRST_MESSAGE_ONLY'" class="chat-lock-bar">
        <div class="chat-lock-bar__info">
          <span class="chat-lock-bar__icon" aria-hidden="true">
            <IconSparkles :size="18" :stroke-width="1.75" />
          </span>
          <p class="chat-lock-bar__text">
            {{ ERR_MAP.FIRST_MESSAGE_ONLY }}
          </p>
        </div>
        <router-link :to="{ name: 'plan-checkout' }" class="chat-lock-bar__cta">
          プランを見る
        </router-link>
      </div>

      <!-- その他の送信制限 -->
      <div v-else-if="effectiveDenial" class="chat-denial-bar" role="status">
        {{ ERR_MAP[effectiveDenial] || 'この相手にメッセージを送ることはできません。' }}
      </div>

      <!-- 通常コンポーザー -->
      <div v-else class="chat-composer">
        <textarea
          ref="composerInput"
          v-model="text"
          class="chat-composer__input"
          rows="1"
          placeholder="メッセージを入力"
          aria-label="メッセージを入力"
          :disabled="sending"
          @input="resizeComposer"
          @keydown="onKeydown"
          @compositionstart="composing = true"
          @compositionend="composing = false"
        />
        <button
          type="button"
          class="chat-composer__send"
          aria-label="メッセージを送信"
          :disabled="!canSend"
          @click="doSend"
        >
          <IconLoader2
            v-if="sending"
            :size="20"
            :stroke-width="2"
            class="chat-spin"
            aria-hidden="true"
          />
          <IconSend v-else :size="20" :stroke-width="1.75" aria-hidden="true" />
        </button>
      </div>
    </footer>

    <!-- 本人確認アンロック案内ボトムシート -->
    <UnlockSheet v-model="unlockOpen" feature="message" />
  </div>
</template>
