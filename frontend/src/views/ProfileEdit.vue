<script setup>
import { ref, reactive, computed, nextTick, onMounted, onBeforeUnmount, onActivated, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  IconArrowLeft,
  IconAward,
  IconCameraPlus,
  IconChartBar,
  IconCheck,
  IconChevronDown,
  IconChevronRight,
  IconCrown,
  IconFileCheck,
  IconPhoto,
  IconShieldCheck,
  IconSparkles,
  IconTrash,
  IconUpload,
  IconX,
} from '@tabler/icons-vue'
import {
  api,
  extractApiError,
  fetchMe, updateMe,
  fetchProfileFields, fetchMyCustomFields, updateMyCustomFields,
  fetchMyPhotos, uploadPhoto, deletePhoto, reorderPhotos,
  listVerifications, uploadVerification, deleteVerification,
} from '@/api'
import { useUser } from '@/stores/useUser'
import ImageCropModal from '@/components/ImageCropModal.vue'
import BottomSheet from '@/components/BottomSheet.vue'
import ConfirmSheet from '@/components/ConfirmSheet.vue'
import StateFeedback from '@/components/StateFeedback.vue'

// 定数（API側のchoicesと揃える）
const BLOODS = ['A', 'B', 'O', 'AB']
const GENDERS = [
  { value: 'male', label: '男性' },
  { value: 'female', label: '女性' },
]
const PREFS = [
  { value: 'male', label: '男性' },
  { value: 'female', label: '女性' },
]
const BIO_MAX = 2000
const MAX_PHOTOS = 5
const PHOTO_SLOTS = [0, 1, 2, 3, 4]
const VALID_TABS = new Set(['basic', 'plus', 'verify'])

const DOCS = [
  {
    key: 'identify',
    label: '身分証明書',
    badge: '必須',
    badgeTone: 'required',
    roleSummary: 'トーク解放・信頼証明（必須）',
    hint: '運転免許証・マイナンバーカード（表面のみ）・パスポート等',
  },
  {
    key: 'single',
    label: '独身証明書',
    badge: 'ゴールドリング条件',
    badgeTone: 'gold',
    roleSummary: 'ゴールドリング達成の条件',
    hint: '公的機関発行の独身証明書（フル確認済ランク）',
  },
  {
    key: 'income',
    label: '年収証明書',
    badge: '任意',
    badgeTone: 'optional',
    roleSummary: '信頼度アップ（任意）',
    hint: '源泉徴収票・確定申告書等',
  },
  {
    key: 'graduate',
    label: '卒業証明書',
    badge: '任意',
    badgeTone: 'optional',
    roleSummary: '信頼度アップ（任意）',
    hint: '最終学歴の卒業証明書',
  },
]

const STATUS_META = {
  none: { label: '未提出', cls: 'pe-status--none' },
  pending: { label: '審査中', cls: 'pe-status--pending' },
  approved: { label: '承認済み', cls: 'pe-status--approved' },
  rejected: { label: '再提出', cls: 'pe-status--rejected' },
}

const TRUST_TIER_META = {
  gold: {
    name: 'ゴールドランク',
    subtitle: '独身証明・フル確認済',
    cls: 'pe-trust-card--gold',
  },
  coral: {
    name: 'コーラルランク',
    subtitle: 'LCIQ・本人確認済',
    cls: 'pe-trust-card--coral',
  },
  navy: {
    name: 'ネイビーランク',
    subtitle: 'プロフィール入力済',
    cls: 'pe-trust-card--navy',
  },
  none: {
    name: 'スタートランク',
    subtitle: '基本プロフィール入力中',
    cls: 'pe-trust-card--none',
  },
}

const router = useRouter()
const route = useRoute()
const userStore = useUser()

const me = ref(null)
const initialLoading = ref(true)
const busy = ref(false)
const saving = ref(false)
const loadError = ref('')
const saveError = ref('')
const verificationError = ref('')
const lciqError = ref('')
const lciqUploading = ref(false)

// 固定項目フォーム（タブ切替時も未保存状態を維持）
const form = reactive({
  nickname: '',
  bio: '',
  main_area: '',
  date_of_birth: '',
  blood_type: '',
  gender: '',
  sexual_object_pref: '',
  share_plus_profile: false,
  lciq_score: '',
})

// 3セグメントタブ制御
function resolveRouteTab(r) {
  if (r.hash === '#verification') return 'verify'
  const qTab = typeof r.query?.tab === 'string' ? r.query.tab : ''
  if (VALID_TABS.has(qTab)) return qTab
  return 'basic'
}

const activeTab = ref(resolveRouteTab(route))

function selectTab(key) {
  if (!VALID_TABS.has(key) || activeTab.value === key) return
  activeTab.value = key
  if (typeof window !== 'undefined' && window.scrollY > 96) {
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }
}

watch(
  () => [route.hash, route.query?.tab],
  ([hash, qTab]) => {
    if (hash === '#verification') {
      activeTab.value = 'verify'
    } else if (typeof qTab === 'string' && VALID_TABS.has(qTab)) {
      activeTab.value = qTab
    }
  }
)

// カスタム項目定義＆値
const fields = ref([])
const customVals = ref({})
const savedCustomValues = ref({})
const isCheckbox = (f) => f.field_type === 'checkbox'
const isRadio = (f) => f.field_type === 'radio'
const isSelect = (f) => f.field_type === 'select'
const isText = (f) => f.field_type === 'text'

const plusFields = computed(() => fields.value.filter((f) => f.category === 'plus'))

// 入力状況・バッジ計算
const bioLength = computed(() => (form.bio || '').length)
const isBioNearLimit = computed(() => bioLength.value >= BIO_MAX - 100)

const isBasicComplete = computed(() =>
  Boolean(
    form.nickname?.trim()
    && form.gender
    && form.date_of_birth
    && form.main_area?.trim()
    && form.bio?.trim()
  )
)

const hasLciqScore = computed(() => {
  const raw = form.lciq_score
  if (raw === '' || raw === null || raw === undefined) return false
  const n = Number(raw)
  return Number.isInteger(n) && n > 0 && n <= 999
})

const hasUnsavedBasicDot = computed(() => photos.value.length === 0 || !isBasicComplete.value)

const hasPendingVerifyDot = computed(() => {
  const idStatus = vMap.value.identify?.status || me.value?.identify_status || 'none'
  return idStatus !== 'approved' || !hasLciqScore.value
})

const tabs = computed(() => [
  { key: 'basic', label: '写真・基本', dot: hasUnsavedBasicDot.value },
  { key: 'plus', label: '詳細・プラス', dot: false },
  { key: 'verify', label: 'LCIQ・書類', dot: hasPendingVerifyDot.value },
])

// 本人確認
const verifsRaw = ref([])
const verificationHeading = ref(null)

async function focusVerificationSection() {
  if (route.hash !== '#verification' || initialLoading.value) return
  if (activeTab.value !== 'verify') {
    activeTab.value = 'verify'
  }
  await nextTick()
  const heading = verificationHeading.value
  if (!heading) return
  heading.focus({ preventScroll: true })
  heading.scrollIntoView({ block: 'start', behavior: 'smooth' })
}

watch(
  [verificationHeading, initialLoading, () => route.hash],
  ([heading, loading, hash]) => {
    if (heading && !loading && hash === '#verification') {
      focusVerificationSection()
    }
  },
  { flush: 'post' }
)

const vMap = computed(() => {
  const m = {}
  for (const v of verifsRaw.value) {
    if (!m[v.doc_type]) m[v.doc_type] = v
  }
  return m
})

const listify = (d) => (Array.isArray(d) ? d : (d?.results || d?.items || []))

function statusMetaFor(docKey) {
  const status = vMap.value[docKey]?.status || 'none'
  return STATUS_META[status] || STATUS_META.none
}

// 信頼ランクサマリー
const trustTier = computed(() => me.value?.trust_tier || me.value?.unlock?.trust_tier || 'none')
const trustMeta = computed(() => TRUST_TIER_META[trustTier.value] || TRUST_TIER_META.none)
const trustLabel = computed(() => me.value?.trust_label || trustMeta.value.subtitle)
const trustNextHint = computed(() => {
  if (trustTier.value === 'gold') {
    return 'すべての確認が完了しています。プロフィールにゴールドリングが表示されています。'
  }
  return me.value?.unlock?.trust_next_hint || '基本プロフィール・LCIQ・書類提出で信頼ランクが上がります。'
})

const trustSteps = computed(() => {
  const identifyApproved = (vMap.value.identify?.status || me.value?.identify_status) === 'approved'
  const singleApproved = vMap.value.single?.status === 'approved'
  return [
    { key: 'basic', label: '基本プロフ', done: isBasicComplete.value },
    { key: 'lciq', label: 'LCIQ', done: Boolean(me.value?.lciq_score) || hasLciqScore.value },
    { key: 'identify', label: '本人確認', done: identifyApproved },
    { key: 'single', label: '独身証明', done: singleApproved },
  ]
})

// ピル選択ヘルパー
function selectGender(val) {
  form.gender = val
}

function selectPref(val) {
  form.sexual_object_pref = val
}

function toggleBloodType(val) {
  form.blood_type = form.blood_type === val ? '' : val
}

function toggleSharePlus() {
  form.share_plus_profile = !form.share_plus_profile
}

// 共通通知/確認シート（alert / confirm 完全置換）
const alertSheet = reactive({
  open: false,
  title: '',
  message: '',
  tone: 'warning',
})
function showNotice(title, message = '', tone = 'warning') {
  alertSheet.title = title
  alertSheet.message = message
  alertSheet.tone = tone
  alertSheet.open = true
}

const confirmSheet = reactive({
  open: false,
  title: '',
  message: '',
  confirmLabel: '削除する',
  tone: 'danger',
  loading: false,
  action: null,
})
function openConfirm({ title, message, confirmLabel = '削除する', tone = 'danger', action }) {
  confirmSheet.title = title
  confirmSheet.message = message
  confirmSheet.confirmLabel = confirmLabel
  confirmSheet.tone = tone
  confirmSheet.loading = false
  confirmSheet.action = action
  confirmSheet.open = true
}
async function runConfirmAction() {
  if (!confirmSheet.action || confirmSheet.loading) return
  confirmSheet.loading = true
  try {
    await confirmSheet.action()
    confirmSheet.open = false
  } finally {
    confirmSheet.loading = false
  }
}

async function refreshMeQuietly() {
  try {
    const fresh = await fetchMe()
    me.value = fresh
    userStore.setMe(fresh)
  } catch {
    // 画面表示は維持
  }
}

// 初期ロード
async function loadAll() {
  initialLoading.value = true
  busy.value = true
  loadError.value = ''
  try {
    const meData = await fetchMe()
    me.value = meData
    userStore.setMe(meData)

    Object.assign(form, {
      nickname: meData.nickname || '',
      bio: meData.bio || '',
      main_area: meData.main_area || '',
      date_of_birth: meData.date_of_birth || '',
      blood_type: meData.blood_type || '',
      gender: meData.gender || '',
      sexual_object_pref: meData.sexual_object_pref || '',
      share_plus_profile: Boolean(meData.share_plus_profile),
      lciq_score: meData.lciq_score ?? '',
    })

    const [defs, vals, vs] = await Promise.all([
      fetchProfileFields(),
      fetchMyCustomFields(),
      listVerifications(),
    ])

    fields.value = listify(defs)
    savedCustomValues.value = { ...vals?.values }
    customVals.value = { ...savedCustomValues.value }

    for (const f of fields.value) {
      const k = f.field_key
      if (isCheckbox(f)) {
        const v = customVals.value[k]
        if (Array.isArray(v)) {
          customVals.value[k] = v.filter(Boolean)
        } else if (typeof v === 'string' && v.length) {
          customVals.value[k] = v.split(',').map((s) => s.trim()).filter(Boolean)
        } else {
          customVals.value[k] = []
        }
      } else if (customVals.value[k] === undefined || customVals.value[k] === null) {
        customVals.value[k] = ''
      }
    }

    await loadPhotos()
    verifsRaw.value = listify(vs)
  } catch (e) {
    loadError.value = extractApiError(
      e,
      'プロフィールを読み込めませんでした。通信状態を確認して再度お試しください。',
    )
  } finally {
    busy.value = false
    initialLoading.value = false
  }
}

onMounted(loadAll)

// 画面復帰時に verification ステータスを再取得
function refreshVerificationsQuietly() {
  listVerifications()
    .then((vs) => {
      verifsRaw.value = listify(vs)
    })
    .catch(() => {})
}

function onVisibilityChange() {
  if (!document.hidden && verifsRaw.value.length) {
    refreshVerificationsQuietly()
  }
}

onMounted(() => document.addEventListener('visibilitychange', onVisibilityChange))
onBeforeUnmount(() => {
  document.removeEventListener('visibilitychange', onVisibilityChange)
  cancelTouchHold()
  clearVerifyPreview()
})
onActivated(refreshVerificationsQuietly)

function goBack() {
  if (window.history.length > 1) {
    router.back()
  } else {
    router.push({ name: 'mypage' })
  }
}

// 保存：固定（LCIQ含む） + 動的差分
async function saveAll() {
  if (saving.value || busy.value) return
  saveError.value = ''

  let parsedLciq = null
  if (form.lciq_score !== '' && form.lciq_score !== null && form.lciq_score !== undefined) {
    const num = Number(form.lciq_score)
    if (!Number.isInteger(num) || num < 0 || num > 999) {
      saveError.value = 'LCIQスコアは0〜999の整数で入力してください。'
      activeTab.value = 'verify'
      return
    }
    parsedLciq = num
  }

  saving.value = true
  busy.value = true
  try {
    const updatedMe = await updateMe({
      ...form,
      lciq_score: parsedLciq,
    })
    me.value = updatedMe
    userStore.setMe(updatedMe)

    const payload = {}
    for (const f of fields.value) {
      const k = f.field_key
      let v = customVals.value[k] ?? ''
      if (isCheckbox(f)) {
        if (Array.isArray(v)) v = v.filter(Boolean).join(',')
        else if (typeof v === 'string') v = v.split(',').map((s) => s.trim()).filter(Boolean).join(',')
      }
      if (v !== (savedCustomValues.value[k] ?? '')) payload[k] = v
    }
    if (Object.keys(payload).length) {
      await updateMyCustomFields(payload)
      savedCustomValues.value = { ...savedCustomValues.value, ...payload }
    }

    router.push({ name: 'mypage' })
  } catch (e) {
    saveError.value = extractApiError(e, '保存に失敗しました。入力内容を確認してください。')
  } finally {
    saving.value = false
    busy.value = false
  }
}

// ---- プロフィール画像（最大5枚・非対称グリッド） ----
const photos = ref([])
const showCrop = ref(false)
const cropFile = ref(null)
const dragging = ref(null)
const dragOver = ref(null)

async function loadPhotos() {
  photos.value = await fetchMyPhotos()
}

function onPhotoFileSelect(e) {
  const f = e.target.files?.[0]
  if (!f) return
  e.target.value = ''
  if (photos.value.length >= MAX_PHOTOS) {
    showNotice('枚数の上限です', `プロフィール画像は最大${MAX_PHOTOS}枚まで登録できます。`)
    return
  }
  cropFile.value = f
  showCrop.value = true
}

async function onCropConfirm(croppedFile) {
  if (busy.value) return
  showCrop.value = false
  cropFile.value = null
  busy.value = true
  try {
    await uploadPhoto(croppedFile)
    await loadPhotos()
    refreshMeQuietly()
  } catch (e) {
    showNotice(
      '画像をアップロードできませんでした',
      extractApiError(e, 'JPEG / PNG / WebP（10MB以下）のファイルを選択してください。'),
      'danger',
    )
  } finally {
    busy.value = false
  }
}

function onCropCancel() {
  showCrop.value = false
  cropFile.value = null
}

function requestPhotoDelete(photoId) {
  openConfirm({
    title: 'この画像を削除しますか？',
    message: '削除するとプロフィールから取り除かれます。',
    confirmLabel: '削除する',
    tone: 'danger',
    action: async () => {
      busy.value = true
      try {
        await deletePhoto(photoId)
        await loadPhotos()
        refreshMeQuietly()
      } catch (e) {
        showNotice(
          '削除できませんでした',
          extractApiError(e, '時間をおいて再度お試しください。'),
          'danger',
        )
      } finally {
        busy.value = false
      }
    },
  })
}

// --- 並び替え（デスクトップ D&D + モバイル タッチ対応） ---
function onDragStart(idx) {
  dragging.value = idx
}
function onDragOverItem(e, idx) {
  e.preventDefault()
  dragOver.value = idx
}
function onDragLeave() {
  dragOver.value = null
}
function onDrop(idx) {
  dragOver.value = null
  applyReorder(idx)
}
function onDragEnd() {
  dragging.value = null
  dragOver.value = null
}

let touchStartIdx = null
let touchStartX = 0
let touchStartY = 0
let touchHoldTimer = null
let touchDragActive = false

function cancelTouchHold() {
  if (touchHoldTimer) {
    clearTimeout(touchHoldTimer)
    touchHoldTimer = null
  }
}

function onTouchStart(idx, e) {
  cancelTouchHold()
  const touch = e.touches?.[0]
  if (!touch) return
  touchStartIdx = idx
  touchStartX = touch.clientX
  touchStartY = touch.clientY
  touchDragActive = false

  touchHoldTimer = setTimeout(() => {
    touchHoldTimer = null
    if (touchStartIdx === idx) {
      touchDragActive = true
      dragging.value = idx
      if (typeof navigator !== 'undefined' && typeof navigator.vibrate === 'function') {
        navigator.vibrate(12)
      }
    }
  }, 300)
}

function onTouchMove(e) {
  const touch = e.touches?.[0]
  if (!touch) return
  if (!touchDragActive) {
    const dx = touch.clientX - touchStartX
    const dy = touch.clientY - touchStartY
    if (Math.hypot(dx, dy) > 8) {
      cancelTouchHold()
      touchStartIdx = null
    }
    return
  }
  e.preventDefault()
  const el = document.elementFromPoint(touch.clientX, touch.clientY)
  const item = el?.closest('[data-photo-idx]')
  if (item) dragOver.value = Number(item.dataset.photoIdx)
}

function onTouchEnd() {
  cancelTouchHold()
  if (touchDragActive && dragOver.value !== null && touchStartIdx !== null) {
    applyReorder(dragOver.value)
  }
  touchStartIdx = null
  touchDragActive = false
  dragging.value = null
  dragOver.value = null
}

function onTouchCancel() {
  cancelTouchHold()
  touchStartIdx = null
  touchDragActive = false
  dragging.value = null
  dragOver.value = null
}

function applyReorder(targetIdx) {
  if (dragging.value === null || dragging.value === targetIdx) {
    dragging.value = null
    return
  }
  const prev = [...photos.value]
  const arr = [...photos.value]
  const [moved] = arr.splice(dragging.value, 1)
  arr.splice(targetIdx, 0, moved)
  photos.value = arr
  dragging.value = null

  const orderedIds = arr.map((p) => p.id)
  reorderPhotos(orderedIds)
    .then(() => refreshMeQuietly())
    .catch((e) => {
      photos.value = prev
      showNotice(
        '並び替えを保存できませんでした',
        extractApiError(e, '元の順番に戻しました。再度お試しください。'),
        'danger',
      )
    })
}

// ---- LCIQ診断画像アップロード / 削除 ----
async function onLciqImageSelect(e) {
  const f = e.target.files?.[0]
  e.target.value = ''
  if (!f || busy.value || lciqUploading.value) return
  lciqError.value = ''
  lciqUploading.value = true
  busy.value = true
  try {
    const fd = new FormData()
    fd.append('image', f)
    const { data } = await api.post('me/lciq-image/', fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    me.value = data
    userStore.setMe(data)
  } catch (err) {
    lciqError.value = extractApiError(
      err,
      '診断結果画像をアップロードできませんでした。JPEG / PNG / WebPをお選びください。',
    )
  } finally {
    lciqUploading.value = false
    busy.value = false
  }
}

function requestLciqImageDelete() {
  openConfirm({
    title: 'LCIQ診断画像を削除しますか？',
    message: '登録済みのスクリーンショットを削除します。スコア数値はそのまま残ります。',
    confirmLabel: '削除する',
    tone: 'danger',
    action: async () => {
      lciqError.value = ''
      busy.value = true
      try {
        await api.delete('me/lciq-image/')
        if (me.value) {
          me.value = { ...me.value, lciq_image_url: null }
          userStore.setMe(me.value)
        }
      } catch (err) {
        lciqError.value = extractApiError(
          err,
          'LCIQ診断画像を削除できませんでした。時間をおいてお試しください。',
        )
      } finally {
        busy.value = false
      }
    },
  })
}

// ---- 本人確認：プレビュー確認 → アップロード / 取り下げ ----
const verifyPreview = reactive({
  open: false,
  docKey: '',
  docLabel: '',
  file: null,
  url: '',
  submitting: false,
})
const retakeInputRef = ref(null)

function clearVerifyPreview() {
  if (verifyPreview.url) {
    URL.revokeObjectURL(verifyPreview.url)
    verifyPreview.url = ''
  }
  verifyPreview.file = null
  verifyPreview.docKey = ''
  verifyPreview.docLabel = ''
  verifyPreview.open = false
  verifyPreview.submitting = false
}

function onVerifyFileSelect(doc, e) {
  const f = e.target.files?.[0]
  e.target.value = ''
  if (!f) return
  verificationError.value = ''
  if (verifyPreview.url) URL.revokeObjectURL(verifyPreview.url)
  verifyPreview.docKey = doc.key
  verifyPreview.docLabel = doc.label
  verifyPreview.file = f
  verifyPreview.url = URL.createObjectURL(f)
  verifyPreview.open = true
}

function triggerRetakeVerify() {
  retakeInputRef.value?.click()
}

function onRetakeVerifyFile(e) {
  const f = e.target.files?.[0]
  e.target.value = ''
  if (!f) return
  if (verifyPreview.url) URL.revokeObjectURL(verifyPreview.url)
  verifyPreview.file = f
  verifyPreview.url = URL.createObjectURL(f)
}

async function submitVerifyPreview() {
  if (!verifyPreview.file || !verifyPreview.docKey || verifyPreview.submitting) return
  verifyPreview.submitting = true
  busy.value = true
  verificationError.value = ''
  try {
    await uploadVerification(verifyPreview.docKey, verifyPreview.file)
    const vs = await listVerifications()
    verifsRaw.value = listify(vs)
    refreshMeQuietly()
    clearVerifyPreview()
  } catch (error) {
    verificationError.value = extractApiError(
      error,
      '書類を提出できませんでした。時間をおいてお試しください。',
    )
    clearVerifyPreview()
  } finally {
    busy.value = false
    verifyPreview.submitting = false
  }
}

function requestVerifyDelete(doc, pk) {
  openConfirm({
    title: `${doc.label}を取り下げますか？`,
    message: '提出済みの画像を取り消します。再度いつでも提出できます。',
    confirmLabel: '取り下げる',
    tone: 'danger',
    action: async () => {
      busy.value = true
      verificationError.value = ''
      try {
        await deleteVerification(pk)
        const vs = await listVerifications()
        verifsRaw.value = listify(vs)
        refreshMeQuietly()
      } catch (error) {
        verificationError.value = extractApiError(
          error,
          '書類を取り下げられませんでした。時間をおいてお試しください。',
        )
      } finally {
        busy.value = false
      }
    },
  })
}
</script>

<template>
  <div class="pe-page">
    <div class="pe-sticky-head">
      <header class="pe-topbar">
        <button type="button" class="pe-icon-btn" aria-label="戻る" @click="goBack">
          <IconArrowLeft :size="22" :stroke-width="1.75" aria-hidden="true" />
        </button>
        <h1 class="pe-topbar__title">プロフィール編集</h1>
        <button
          v-if="me && !loadError"
          type="button"
          class="pe-topbar__save"
          :disabled="busy || saving"
          :aria-busy="saving"
          @click="saveAll"
        >
          {{ saving ? '保存中…' : '保存' }}
        </button>
        <span v-else class="pe-topbar__spacer" aria-hidden="true" />
      </header>

      <nav
        v-if="me && !loadError && !initialLoading"
        class="pe-tabs"
        role="tablist"
        aria-label="編集セクション"
      >
        <button
          v-for="tab in tabs"
          :id="`pe-tab-${tab.key}`"
          :key="tab.key"
          type="button"
          role="tab"
          class="pe-tab"
          :class="{ 'is-active': activeTab === tab.key }"
          :aria-selected="activeTab === tab.key"
          :aria-controls="`pe-panel-${tab.key}`"
          @click="selectTab(tab.key)"
        >
          <span class="pe-tab__label">{{ tab.label }}</span>
          <span v-if="tab.dot" class="pe-tab__dot" aria-hidden="true" />
          <span v-if="tab.dot" class="visually-hidden">（未完了項目あり）</span>
        </button>
      </nav>
    </div>

    <StateFeedback
      v-if="loadError"
      state="error"
      title="プロフィールを読み込めませんでした"
      :message="loadError"
      action-label="もう一度読み込む"
      @retry="loadAll"
    />

    <StateFeedback
      v-else-if="initialLoading || !me"
      state="loading"
      title="プロフィールを読み込み中…"
    />

    <div v-else class="pe-body">
      <!-- ═══ TAB 1: 写真・基本 ═══ -->
      <div
        v-if="activeTab === 'basic'"
        id="pe-panel-basic"
        role="tabpanel"
        aria-labelledby="pe-tab-basic"
        class="pe-panel"
      >
        <!-- プロフィール写真（Pairs/Hinge風 非対称5枚グリッド） -->
        <section class="pe-card" aria-labelledby="pe-photos-title">
          <div class="pe-card__head">
            <div class="pe-card__title-wrap">
              <IconPhoto :size="18" :stroke-width="1.75" class="pe-card__icon" aria-hidden="true" />
              <h2 id="pe-photos-title" class="pe-card__title">プロフィール写真</h2>
            </div>
            <span class="pe-counter tabular-nums">{{ photos.length }} / {{ MAX_PHOTOS }}</span>
          </div>

          <!-- 0枚時：大きく押しやすい招待タイル -->
          <label v-if="photos.length === 0" class="pe-photo-empty-add">
            <span class="pe-photo-empty-add__icon" aria-hidden="true">
              <IconCameraPlus :size="28" :stroke-width="1.75" />
            </span>
            <span class="pe-photo-empty-add__title">メイン写真を追加しよう</span>
            <span class="pe-photo-empty-add__sub">
              自然な笑顔の写真が選ばれやすいです（最大{{ MAX_PHOTOS }}枚）
            </span>
            <input
              type="file"
              accept="image/*"
              class="visually-hidden"
              :disabled="busy"
              @change="onPhotoFileSelect"
            />
          </label>

          <!-- 1〜5枚時：左上2×2メイン＋サブ4枚の非対称ベントグリッド -->
          <div v-else class="pe-photo-grid">
            <template v-for="slotIdx in PHOTO_SLOTS" :key="slotIdx">
              <div
                v-if="photos[slotIdx]"
                :data-photo-idx="slotIdx"
                class="pe-photo-tile"
                :class="[
                  `pe-photo-slot--${slotIdx}`,
                  {
                    'is-main': slotIdx === 0,
                    'is-dragging': dragging === slotIdx,
                    'is-dragover': dragOver === slotIdx && dragging !== slotIdx,
                  },
                ]"
                draggable="true"
                @dragstart="onDragStart(slotIdx)"
                @dragover="(e) => onDragOverItem(e, slotIdx)"
                @dragleave="onDragLeave"
                @drop="onDrop(slotIdx)"
                @dragend="onDragEnd"
                @touchstart="(e) => onTouchStart(slotIdx, e)"
                @touchmove="onTouchMove"
                @touchend="onTouchEnd"
                @touchcancel="onTouchCancel"
              >
                <img
                  :src="photos[slotIdx].image_url || '/img/noimage.jpg'"
                  :alt="`プロフィール写真 ${slotIdx + 1}`"
                />
                <span v-if="slotIdx === 0" class="pe-photo-main-badge">メイン</span>
                <button
                  type="button"
                  class="pe-photo-delete"
                  :aria-label="`写真${slotIdx + 1}を削除`"
                  @click.stop="requestPhotoDelete(photos[slotIdx].id)"
                  @touchstart.stop
                >
                  <IconX :size="14" :stroke-width="2.2" aria-hidden="true" />
                </button>
                <span class="pe-photo-order tabular-nums" aria-hidden="true">{{ slotIdx + 1 }}</span>
              </div>

              <label
                v-else
                class="pe-photo-tile pe-photo-add"
                :class="[
                  `pe-photo-slot--${slotIdx}`,
                  { 'pe-photo-add--next': slotIdx === photos.length },
                ]"
                :aria-label="`写真${slotIdx + 1}を追加`"
              >
                <IconCameraPlus
                  :size="slotIdx === photos.length ? 22 : 18"
                  :stroke-width="1.75"
                  aria-hidden="true"
                />
                <span class="pe-photo-add__label">
                  {{ slotIdx === photos.length ? '追加' : `${slotIdx + 1}枚目` }}
                </span>
                <input
                  type="file"
                  accept="image/*"
                  class="visually-hidden"
                  :disabled="busy"
                  @change="onPhotoFileSelect"
                />
              </label>
            </template>
          </div>

          <p class="pe-help">
            ドラッグ（スマホは長押し）で順番を入れ替えできます。1枚目がメイン写真として表示されます。
          </p>
        </section>

        <!-- 基本情報（1タップピル＋フル幅1行入力） -->
        <section class="pe-card" aria-labelledby="pe-basic-title">
          <div class="pe-card__head">
            <h2 id="pe-basic-title" class="pe-card__title">基本情報</h2>
          </div>

          <div class="pe-fields">
            <div class="pe-field">
              <label for="pe-nickname" class="pe-label">ニックネーム</label>
              <input
                id="pe-nickname"
                v-model="form.nickname"
                type="text"
                class="form-control"
                maxlength="50"
                autocomplete="nickname"
                placeholder="表示名を入力"
              />
            </div>

            <div class="pe-field">
              <label for="pe-main-area" class="pe-label">居住地</label>
              <input
                id="pe-main-area"
                v-model="form.main_area"
                type="text"
                class="form-control"
                maxlength="100"
                placeholder="例：東京都 渋谷区"
              />
            </div>

            <div class="pe-field">
              <label for="pe-dob" class="pe-label">生年月日</label>
              <input
                id="pe-dob"
                v-model="form.date_of_birth"
                type="date"
                class="form-control"
              />
            </div>

            <div class="pe-field">
              <span id="pe-gender-label" class="pe-label">性別</span>
              <div class="pe-seg pe-seg--2" role="radiogroup" aria-labelledby="pe-gender-label">
                <button
                  v-for="g in GENDERS"
                  :key="g.value"
                  type="button"
                  role="radio"
                  class="pe-seg__btn"
                  :class="{ 'is-selected': form.gender === g.value }"
                  :aria-checked="form.gender === g.value"
                  @click="selectGender(g.value)"
                >
                  {{ g.label }}
                </button>
              </div>
            </div>

            <div class="pe-field">
              <span id="pe-pref-label" class="pe-label">お相手の対象</span>
              <div class="pe-seg pe-seg--2" role="radiogroup" aria-labelledby="pe-pref-label">
                <button
                  v-for="s in PREFS"
                  :key="s.value"
                  type="button"
                  role="radio"
                  class="pe-seg__btn"
                  :class="{ 'is-selected': form.sexual_object_pref === s.value }"
                  :aria-checked="form.sexual_object_pref === s.value"
                  @click="selectPref(s.value)"
                >
                  {{ s.label }}
                </button>
              </div>
            </div>

            <div class="pe-field">
              <div class="pe-label-row">
                <span id="pe-blood-label" class="pe-label">血液型</span>
                <span class="pe-label-hint">任意・再タップで解除</span>
              </div>
              <div class="pe-seg pe-seg--4" role="radiogroup" aria-labelledby="pe-blood-label">
                <button
                  v-for="b in BLOODS"
                  :key="b"
                  type="button"
                  role="radio"
                  class="pe-seg__btn"
                  :class="{ 'is-selected': form.blood_type === b }"
                  :aria-checked="form.blood_type === b"
                  @click="toggleBloodType(b)"
                >
                  {{ b }}型
                </button>
              </div>
            </div>

            <div class="pe-field">
              <div class="pe-label-row">
                <label for="pe-bio" class="pe-label">自己紹介</label>
                <span
                  class="pe-bio-counter tabular-nums"
                  :class="{ 'is-near-limit': isBioNearLimit }"
                  aria-live="polite"
                >
                  {{ bioLength }} / {{ BIO_MAX }}
                </span>
              </div>
              <textarea
                id="pe-bio"
                v-model="form.bio"
                rows="5"
                :maxlength="BIO_MAX"
                class="form-control"
                placeholder="休日の過ごし方や大切にしている価値観などを書いてみましょう"
              />
            </div>
          </div>
        </section>
      </div>

      <!-- ═══ TAB 2: 詳細・プラス ═══ -->
      <div
        v-else-if="activeTab === 'plus'"
        id="pe-panel-plus"
        role="tabpanel"
        aria-labelledby="pe-tab-plus"
        class="pe-panel"
      >
        <!-- おすすめ精度UP導線（質問回答） -->
        <section class="pe-card pe-reco-card" aria-label="おすすめプロフィール質問">
          <div class="pe-reco-card__lead">
            <span class="pe-reco-card__icon" aria-hidden="true">
              <IconSparkles :size="20" :stroke-width="1.75" />
            </span>
            <div class="pe-reco-card__copy">
              <p class="pe-reco-card__title">AI仲人あおいさんのおすすめ</p>
              <p class="pe-reco-card__desc">回答が増えるほど、価値観の合うお相手が見つかりやすくなります。</p>
            </div>
          </div>
          <router-link to="/questions" class="pe-soft-cta">
            <span>質問に答えて精度を高める</span>
            <IconChevronRight :size="18" :stroke-width="1.75" aria-hidden="true" />
          </router-link>
        </section>

        <!-- プラスプロフィール -->
        <section class="pe-card" aria-labelledby="pe-plus-title">
          <div class="pe-card__head">
            <h2 id="pe-plus-title" class="pe-card__title">プラスプロフィール</h2>
          </div>

          <div class="pe-toggle-row" @click="toggleSharePlus">
            <div class="pe-toggle-row__text">
              <span id="pe-share-plus-label" class="pe-toggle-row__label">
                プラスプロフィールを公開する
              </span>
              <span id="pe-share-plus-desc" class="pe-toggle-row__sub">
                本人確認済みでマッチが成立し、追加オプションを利用中の相手だけが閲覧できます。
              </span>
            </div>
            <button
              type="button"
              role="switch"
              class="pe-switch"
              :class="{ 'is-on': form.share_plus_profile }"
              :aria-checked="form.share_plus_profile"
              aria-labelledby="pe-share-plus-label"
              aria-describedby="pe-share-plus-desc"
              @click.stop="toggleSharePlus"
            >
              <span class="pe-switch__track" aria-hidden="true">
                <span class="pe-switch__thumb" />
              </span>
            </button>
          </div>

          <div v-if="plusFields.length" class="pe-fields">
            <div v-for="f in plusFields" :key="f.field_key" class="pe-field">
              <label class="pe-label">{{ f.field_label }}</label>

              <input
                v-if="isText(f)"
                v-model="customVals[f.field_key]"
                type="text"
                class="form-control"
              />

              <div v-else-if="isSelect(f)" class="pe-select-wrap">
                <select
                  v-model="customVals[f.field_key]"
                  class="pe-select"
                  :class="{ 'is-placeholder': !customVals[f.field_key] }"
                  :aria-label="f.field_label"
                >
                  <option value="">選択してください</option>
                  <option v-for="c in f.choices" :key="c" :value="c">{{ c }}</option>
                </select>
                <IconChevronDown
                  :size="18"
                  :stroke-width="1.75"
                  class="pe-select-wrap__icon"
                  aria-hidden="true"
                />
              </div>

              <div v-else-if="isRadio(f)" class="pe-chips" role="radiogroup" :aria-label="f.field_label">
                <label
                  v-for="(c, i) in f.choices"
                  :key="c"
                  :for="`plus-r-${f.field_key}-${i}`"
                  class="pe-chip"
                  :class="{ 'is-selected': customVals[f.field_key] === c }"
                >
                  <input
                    :id="`plus-r-${f.field_key}-${i}`"
                    v-model="customVals[f.field_key]"
                    type="radio"
                    :name="`plus-${f.field_key}`"
                    :value="c"
                    class="visually-hidden"
                  />
                  <span>{{ c }}</span>
                </label>
              </div>

              <div v-else-if="isCheckbox(f)" class="pe-chips" role="group" :aria-label="f.field_label">
                <label
                  v-for="(c, i) in f.choices"
                  :key="c"
                  :for="`plus-cb-${f.field_key}-${i}`"
                  class="pe-chip"
                  :class="{ 'is-selected': Array.isArray(customVals[f.field_key]) && customVals[f.field_key].includes(c) }"
                >
                  <input
                    :id="`plus-cb-${f.field_key}-${i}`"
                    v-model="customVals[f.field_key]"
                    type="checkbox"
                    :value="c"
                    class="visually-hidden"
                  />
                  <span>{{ c }}</span>
                </label>
              </div>
            </div>
          </div>

          <p v-else class="pe-help">
            現在設定可能なプラスプロフィール項目はありません。
          </p>
        </section>
      </div>

      <!-- ═══ TAB 3: LCIQ・書類 ═══ -->
      <div
        v-else
        id="pe-panel-verify"
        role="tabpanel"
        aria-labelledby="pe-tab-verify"
        class="pe-panel"
      >
        <!-- 信頼ランク（ゴールドリング）サマリー -->
        <section class="pe-trust-card" :class="trustMeta.cls" aria-label="信頼ランク">
          <div class="pe-trust-card__head">
            <span class="pe-trust-card__ring" aria-hidden="true">
              <IconCrown v-if="trustTier === 'gold'" :size="20" :stroke-width="1.9" />
              <IconAward v-else :size="20" :stroke-width="1.9" />
            </span>
            <div class="pe-trust-card__meta">
              <span class="pe-trust-card__eyebrow">現在の信頼ランク</span>
              <p class="pe-trust-card__title">{{ trustMeta.name }}</p>
              <p v-if="trustLabel" class="pe-trust-card__sub">{{ trustLabel }}</p>
            </div>
          </div>

          <p class="pe-trust-card__hint">{{ trustNextHint }}</p>

          <ul class="pe-trust-steps" aria-label="ランク達成ステップ">
            <li
              v-for="step in trustSteps"
              :key="step.key"
              class="pe-trust-step"
              :class="{ 'is-done': step.done }"
            >
              <IconCheck v-if="step.done" :size="12" :stroke-width="2.6" aria-hidden="true" />
              <span>{{ step.label }}</span>
            </li>
          </ul>
        </section>

        <!-- LCIQスコア・診断画像 -->
        <section class="pe-card" aria-labelledby="pe-lciq-title">
          <div class="pe-card__head">
            <div class="pe-card__title-wrap">
              <IconChartBar :size="18" :stroke-width="1.75" class="pe-card__icon pe-card__icon--lciq" aria-hidden="true" />
              <h2 id="pe-lciq-title" class="pe-card__title">LCIQスコア・診断結果</h2>
            </div>
            <router-link to="/h2lciq" class="pe-lciq-link">
              <span>診断ガイド</span>
              <IconChevronRight :size="16" :stroke-width="1.9" aria-hidden="true" />
            </router-link>
          </div>

          <div class="pe-fields">
            <div class="pe-field">
              <div class="pe-label-row">
                <label for="pe-lciq-score" class="pe-label">LCIQスコア</label>
                <span class="pe-label-hint">0〜100点目安（最大999）</span>
              </div>
              <div class="pe-lciq-input-wrap">
                <input
                  id="pe-lciq-score"
                  v-model="form.lciq_score"
                  type="number"
                  inputmode="numeric"
                  min="0"
                  max="999"
                  step="1"
                  class="form-control pe-lciq-input tabular-nums"
                  placeholder="例：75（0〜100点目安）"
                />
                <span class="pe-lciq-unit" aria-hidden="true">点</span>
              </div>
              <p class="pe-help">
                スコアを入力後、画面下の「変更を保存する」または右上の「保存」で反映されます。
              </p>
            </div>

            <div class="pe-field">
              <span class="pe-label">診断結果スクリーンショット（任意）</span>

              <p v-if="lciqError" role="alert" class="pe-inline-error">
                {{ lciqError }}
              </p>

              <div v-if="me.lciq_image_url" class="pe-lciq-preview">
                <div class="pe-lciq-preview__thumb">
                  <img :src="me.lciq_image_url" alt="登録済みのLCIQ診断結果画像" />
                </div>
                <div class="pe-lciq-preview__actions">
                  <label class="pe-doc-btn pe-doc-btn--upload">
                    <IconUpload :size="16" :stroke-width="1.75" aria-hidden="true" />
                    <span>{{ lciqUploading ? '送信中…' : '画像を変更' }}</span>
                    <input
                      type="file"
                      accept="image/*"
                      class="visually-hidden"
                      :disabled="busy || lciqUploading"
                      @change="onLciqImageSelect"
                    />
                  </label>
                  <button
                    type="button"
                    class="pe-doc-btn pe-doc-btn--ghost"
                    :disabled="busy || lciqUploading"
                    @click="requestLciqImageDelete"
                  >
                    <IconTrash :size="16" :stroke-width="1.75" aria-hidden="true" />
                    <span>削除</span>
                  </button>
                </div>
              </div>

              <label v-else class="pe-lciq-upload-box">
                <IconUpload :size="18" :stroke-width="1.75" aria-hidden="true" />
                <span>{{ lciqUploading ? 'アップロード中…' : '診断結果の画像を登録する' }}</span>
                <input
                  type="file"
                  accept="image/*"
                  class="visually-hidden"
                  :disabled="busy || lciqUploading"
                  @change="onLciqImageSelect"
                />
              </label>
            </div>
          </div>
        </section>

        <!-- 本人確認書類（4種） -->
        <section class="pe-card" aria-labelledby="verification">
          <div class="pe-card__head">
            <div class="pe-card__title-wrap">
              <IconShieldCheck :size="18" :stroke-width="1.75" class="pe-card__icon" aria-hidden="true" />
              <h2
                id="verification"
                ref="verificationHeading"
                class="pe-card__title"
                tabindex="-1"
              >
                本人確認・各種証明書
              </h2>
            </div>
          </div>

          <p v-if="verificationError" role="alert" class="pe-inline-error">
            {{ verificationError }}
          </p>

          <ul class="pe-doc-list">
            <li
              v-for="doc in DOCS"
              :key="doc.key"
              class="pe-doc-item"
              :class="{ 'pe-doc-item--gold': doc.badgeTone === 'gold' }"
            >
              <div class="pe-doc-item__head">
                <div class="pe-doc-item__info">
                  <div class="pe-doc-item__name-row">
                    <span class="pe-doc-item__name">{{ doc.label }}</span>
                    <span
                      class="pe-doc-badge"
                      :class="`pe-doc-badge--${doc.badgeTone}`"
                    >
                      {{ doc.badge }}
                    </span>
                  </div>
                  <p class="pe-doc-item__role">{{ doc.roleSummary }}</p>
                  <p class="pe-doc-item__hint">{{ doc.hint }}</p>
                </div>
                <span class="pe-status" :class="statusMetaFor(doc.key).cls">
                  <IconCheck
                    v-if="vMap[doc.key]?.status === 'approved'"
                    :size="13"
                    :stroke-width="2.4"
                    aria-hidden="true"
                  />
                  <span>{{ statusMetaFor(doc.key).label }}</span>
                </span>
              </div>

              <p
                v-if="vMap[doc.key]?.status === 'rejected' && (vMap[doc.key]?.note || vMap[doc.key]?.review_note || vMap[doc.key]?.reason)"
                class="pe-doc-reject-reason"
                role="status"
              >
                差し戻し理由：{{ vMap[doc.key].note || vMap[doc.key].review_note || vMap[doc.key].reason }}
              </p>

              <details v-if="doc.key === 'single'" class="pe-doc-guide">
                <summary class="pe-doc-guide__summary">独身証明書の取得方法を見る</summary>
                <div class="pe-doc-guide__body">
                  <p>本籍地のある市区町村役場の窓口、または郵送請求で取得できます（手数料は自治体により300円前後）。</p>
                  <p>申請書に必要事項を記入し、本人確認書類の写し・定額小為替・返信用封筒を同封すれば郵送でも取り寄せ可能です。</p>
                </div>
              </details>

              <div
                v-if="!vMap[doc.key] || vMap[doc.key].status !== 'approved'"
                class="pe-doc-item__actions"
              >
                <label
                  v-if="!vMap[doc.key] || vMap[doc.key].status === 'rejected'"
                  class="pe-doc-btn pe-doc-btn--upload"
                >
                  <IconUpload :size="16" :stroke-width="1.75" aria-hidden="true" />
                  <span>{{ vMap[doc.key]?.status === 'rejected' ? '再提出する' : '書類を選択' }}</span>
                  <input
                    type="file"
                    accept="image/*"
                    class="visually-hidden"
                    :disabled="busy"
                    @change="(e) => onVerifyFileSelect(doc, e)"
                  />
                </label>

                <button
                  v-if="vMap[doc.key] && vMap[doc.key].status !== 'approved'"
                  type="button"
                  class="pe-doc-btn pe-doc-btn--ghost"
                  :disabled="busy"
                  @click="requestVerifyDelete(doc, vMap[doc.key].id)"
                >
                  <IconTrash :size="16" :stroke-width="1.75" aria-hidden="true" />
                  <span>取り下げ</span>
                </button>
              </div>
            </li>
          </ul>

          <ul class="pe-verify-checklist" aria-label="提出時のご案内">
            <li>審査目安：通常24時間以内に完了します。</li>
            <li>マイナンバーカードは「表面のみ」ご提出ください（裏面の個人番号は不要です）。</li>
            <li>JPEG / PNG / WebP 対応。提出画像は審査専用で非公開とし、一般会員には表示されません。</li>
          </ul>
        </section>
      </div>

      <!-- タブ末尾の主CTA（全タブ共通で全項目を一括保存） -->
      <div class="pe-submit-area">
        <p v-if="saveError" role="alert" class="pe-inline-error">{{ saveError }}</p>
        <button
          type="button"
          class="pe-primary-cta"
          :disabled="busy || saving"
          :aria-busy="saving"
          @click="saveAll"
        >
          {{ saving ? '保存中…' : '変更を保存する' }}
        </button>
      </div>
    </div>

    <!-- プロフィール写真トリミング（看板カードと完全一致の 4:5 比率） -->
    <ImageCropModal
      :show="showCrop"
      :file="cropFile"
      :aspect-ratio="4 / 5"
      title="写真を調整"
      @confirm="onCropConfirm"
      @cancel="onCropCancel"
    />

    <!-- 証明書アップロード前プレビュー＆撮り直し確認 -->
    <BottomSheet
      v-model="verifyPreview.open"
      :title="`${verifyPreview.docLabel}の提出確認`"
      :close-on-backdrop="!verifyPreview.submitting"
      :close-on-esc="!verifyPreview.submitting"
      elevated
      @close="clearVerifyPreview"
    >
      <div class="pe-verify-preview">
        <div class="pe-verify-preview__frame">
          <img
            v-if="verifyPreview.url"
            :src="verifyPreview.url"
            :alt="`${verifyPreview.docLabel}のプレビュー`"
            class="pe-verify-preview__img"
          />
        </div>
        <div class="pe-verify-preview__note">
          <IconFileCheck :size="18" :stroke-width="1.75" aria-hidden="true" />
          <ul class="pe-verify-preview__list">
            <li>文字・生年月日・発行元がブレずに読めることをご確認ください。</li>
            <li>マイナンバーカードは「表面のみ」ご提出ください（裏面は不要です）。</li>
            <li>審査は通常24時間以内に完了し、画像は非公開で審査担当者のみが確認します。</li>
          </ul>
        </div>
        <input
          ref="retakeInputRef"
          type="file"
          accept="image/*"
          class="visually-hidden"
          @change="onRetakeVerifyFile"
        />
      </div>

      <template #footer>
        <div class="pe-verify-preview__actions">
          <button
            type="button"
            class="pe-primary-cta"
            :disabled="verifyPreview.submitting"
            :aria-busy="verifyPreview.submitting"
            @click="submitVerifyPreview"
          >
            {{ verifyPreview.submitting ? '送信中…' : 'この画像で提出する' }}
          </button>
          <button
            type="button"
            class="pe-secondary-cta"
            :disabled="verifyPreview.submitting"
            @click="triggerRetakeVerify"
          >
            別の画像を選び直す
          </button>
        </div>
      </template>
    </BottomSheet>

    <!-- 削除・取り下げ確認シート -->
    <ConfirmSheet
      v-model="confirmSheet.open"
      :title="confirmSheet.title"
      :message="confirmSheet.message"
      :confirm-label="confirmSheet.confirmLabel"
      :tone="confirmSheet.tone"
      :loading="confirmSheet.loading"
      :close-on-confirm="false"
      @confirm="runConfirmAction"
    />

    <!-- 通知シート（alert 置換） -->
    <ConfirmSheet
      v-model="alertSheet.open"
      mode="alert"
      :title="alertSheet.title"
      :message="alertSheet.message"
      :tone="alertSheet.tone"
      confirm-label="OK"
    />
  </div>
</template>
