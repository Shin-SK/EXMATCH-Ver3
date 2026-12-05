<script setup>
import { ref, reactive, computed, onMounted, onBeforeUnmount, onActivated, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  IconArrowLeft,
  IconCameraPlus,
  IconCheck,
  IconChevronRight,
  IconFileCheck,
  IconPhoto,
  IconShieldCheck,
  IconSparkles,
  IconTrash,
  IconUpload,
  IconX,
} from '@tabler/icons-vue'
import {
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

const DOCS = [
  {
    key: 'identify',
    label: '身分証明書',
    hint: '運転免許証・マイナンバーカード・パスポート等（写真鮮明化・トーク解放）',
    required: true,
  },
  {
    key: 'single',
    label: '独身証明書',
    hint: '公的機関発行の独身証明書（信頼バッジ対象）',
    required: false,
  },
  {
    key: 'income',
    label: '年収証明書',
    hint: '源泉徴収票・確定申告書等（信頼バッジ対象）',
    required: false,
  },
  {
    key: 'graduate',
    label: '卒業証明書',
    hint: '最終学歴の卒業証明書（信頼バッジ対象）',
    required: false,
  },
]

const STATUS_META = {
  none: { label: '未提出', cls: 'pe-status--none' },
  pending: { label: '審査中', cls: 'pe-status--pending' },
  approved: { label: '承認済み', cls: 'pe-status--approved' },
  rejected: { label: '再提出', cls: 'pe-status--rejected' },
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

// 固定項目フォーム
const form = reactive({
  nickname: '',
  bio: '',
  main_area: '',
  date_of_birth: '',
  blood_type: '',
  gender: '',
  sexual_object_pref: '',
  share_plus_profile: false,
})

// カスタム項目定義＆値
const fields = ref([])
const customVals = ref({})
const savedCustomValues = ref({})
const isCheckbox = (f) => f.field_type === 'checkbox'
const isRadio = (f) => f.field_type === 'radio'
const isSelect = (f) => f.field_type === 'select'
const isText = (f) => f.field_type === 'text'

const plusFields = computed(() => fields.value.filter((f) => f.category === 'plus'))

// 本人確認
const verifsRaw = ref([])
const verificationHeading = ref(null)

watch(
  [verificationHeading, () => route.hash],
  ([heading, hash]) => {
    if (heading && hash === '#verification') {
      heading.focus({ preventScroll: true })
      heading.scrollIntoView({ block: 'start', behavior: 'smooth' })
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

// 保存：固定 + 動的
async function saveAll() {
  if (saving.value || busy.value) return
  saving.value = true
  busy.value = true
  saveError.value = ''
  try {
    const updatedMe = await updateMe({ ...form })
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

// ---- プロフィール画像（複数枚） ----
const photos = ref([])
const MAX_PHOTOS = 5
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
    userStore.fetchMe().catch(() => {})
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
        userStore.fetchMe().catch(() => {})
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
function onTouchStart(idx) {
  touchStartIdx = idx
  dragging.value = idx
}
function onTouchMove(e) {
  const touch = e.touches[0]
  if (!touch) return
  const el = document.elementFromPoint(touch.clientX, touch.clientY)
  const item = el?.closest('[data-photo-idx]')
  if (item) dragOver.value = Number(item.dataset.photoIdx)
}
function onTouchEnd() {
  if (dragOver.value !== null && touchStartIdx !== null) {
    applyReorder(dragOver.value)
  }
  touchStartIdx = null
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
    .then(() => userStore.fetchMe().catch(() => {}))
    .catch((e) => {
      photos.value = prev
      showNotice(
        '並び替えを保存できませんでした',
        extractApiError(e, '元の順番に戻しました。再度お試しください。'),
        'danger',
      )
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
    userStore.fetchMe().catch(() => {})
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
        userStore.fetchMe().catch(() => {})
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
      <!-- プロフィール写真（最大5枚） -->
      <section class="pe-card" aria-labelledby="pe-photos-title">
        <div class="pe-card__head">
          <div class="pe-card__title-wrap">
            <IconPhoto :size="18" :stroke-width="1.75" class="pe-card__icon" aria-hidden="true" />
            <h2 id="pe-photos-title" class="pe-card__title">プロフィール写真</h2>
          </div>
          <span class="pe-counter tabular-nums">{{ photos.length }} / {{ MAX_PHOTOS }}</span>
        </div>

        <div class="pe-photo-grid">
          <div
            v-for="(photo, idx) in photos"
            :key="photo.id"
            :data-photo-idx="idx"
            class="pe-photo-tile"
            :class="{
              'is-dragging': dragging === idx,
              'is-dragover': dragOver === idx && dragging !== idx,
            }"
            draggable="true"
            @dragstart="onDragStart(idx)"
            @dragover="(e) => onDragOverItem(e, idx)"
            @dragleave="onDragLeave"
            @drop="onDrop(idx)"
            @dragend="onDragEnd"
            @touchstart.prevent="onTouchStart(idx)"
            @touchmove.prevent="onTouchMove"
            @touchend="onTouchEnd"
          >
            <img :src="photo.image_url || '/img/noimage.jpg'" :alt="`プロフィール写真 ${idx + 1}`" />
            <span v-if="idx === 0" class="pe-photo-main-badge">メイン</span>
            <button
              type="button"
              class="pe-photo-delete"
              :aria-label="`写真${idx + 1}を削除`"
              @click.stop="requestPhotoDelete(photo.id)"
              @touchstart.stop
            >
              <IconX :size="14" :stroke-width="2.2" aria-hidden="true" />
            </button>
            <span class="pe-photo-order tabular-nums" aria-hidden="true">{{ idx + 1 }}</span>
          </div>

          <label v-if="photos.length < MAX_PHOTOS" class="pe-photo-tile pe-photo-add">
            <IconCameraPlus :size="24" :stroke-width="1.75" aria-hidden="true" />
            <span class="pe-photo-add__label">写真を追加</span>
            <input
              type="file"
              accept="image/*"
              class="visually-hidden"
              :disabled="busy"
              @change="onPhotoFileSelect"
            />
          </label>
        </div>

        <p class="pe-help">
          ドラッグ（スマホは長押し）で並び替えできます。1枚目がメイン写真として表示されます。
        </p>
      </section>

      <!-- 基本情報 -->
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

          <div class="pe-field-row">
            <div class="pe-field">
              <label for="pe-gender" class="pe-label">性別</label>
              <select id="pe-gender" v-model="form.gender" class="form-select">
                <option value="">未設定</option>
                <option v-for="g in GENDERS" :key="g.value" :value="g.value">{{ g.label }}</option>
              </select>
            </div>

            <div class="pe-field">
              <label for="pe-pref" class="pe-label">お相手の対象</label>
              <select id="pe-pref" v-model="form.sexual_object_pref" class="form-select">
                <option value="">未設定</option>
                <option v-for="s in PREFS" :key="s.value" :value="s.value">{{ s.label }}</option>
              </select>
            </div>
          </div>

          <div class="pe-field-row">
            <div class="pe-field">
              <label for="pe-blood" class="pe-label">血液型</label>
              <select id="pe-blood" v-model="form.blood_type" class="form-select">
                <option value="">未設定</option>
                <option v-for="b in BLOODS" :key="b" :value="b">{{ b }}型</option>
              </select>
            </div>

            <div class="pe-field">
              <label for="pe-dob" class="pe-label">生年月日</label>
              <input id="pe-dob" v-model="form.date_of_birth" type="date" class="form-control" />
            </div>
          </div>

          <div class="pe-field">
            <label for="pe-bio" class="pe-label">自己紹介</label>
            <textarea
              id="pe-bio"
              v-model="form.bio"
              rows="4"
              class="form-control"
              placeholder="休日の過ごし方や大切にしている価値観などを書いてみましょう"
            />
          </div>
        </div>
      </section>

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
      <section v-if="plusFields.length" class="pe-card" aria-labelledby="pe-plus-title">
        <div class="pe-card__head">
          <h2 id="pe-plus-title" class="pe-card__title">プラスプロフィール</h2>
        </div>

        <label class="pe-toggle-row">
          <input v-model="form.share_plus_profile" type="checkbox" class="pe-toggle-row__check" />
          <span class="pe-toggle-row__text">
            <span class="pe-toggle-row__label">プラスプロフィールを公開する</span>
            <span class="pe-toggle-row__sub">
              本人確認済みでマッチが成立し、追加オプションを利用中の相手だけが閲覧できます。
            </span>
          </span>
        </label>

        <div class="pe-fields">
          <div v-for="f in plusFields" :key="f.field_key" class="pe-field">
            <label class="pe-label">{{ f.field_label }}</label>

            <input
              v-if="isText(f)"
              v-model="customVals[f.field_key]"
              type="text"
              class="form-control"
            />

            <select
              v-else-if="isSelect(f)"
              v-model="customVals[f.field_key]"
              class="form-select"
            >
              <option value="">未選択</option>
              <option v-for="c in f.choices" :key="c" :value="c">{{ c }}</option>
            </select>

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
          <li v-for="doc in DOCS" :key="doc.key" class="pe-doc-item">
            <div class="pe-doc-item__head">
              <div class="pe-doc-item__info">
                <div class="pe-doc-item__name-row">
                  <span class="pe-doc-item__name">{{ doc.label }}</span>
                  <span v-if="doc.required" class="pe-doc-item__req">必須</span>
                </div>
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

        <p class="pe-help">
          JPEG / PNG / WebP に対応しています。提出画像は審査目的のみに使用し、一般会員には公開されません。
        </p>
      </section>

      <!-- フロー末尾の主CTA -->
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

    <!-- プロフィール写真トリミング -->
    <ImageCropModal
      :show="showCrop"
      :file="cropFile"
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
          <p>文字や生年月日がブレずに読めることをご確認ください。画像は非公開で審査担当者のみが確認します。</p>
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
