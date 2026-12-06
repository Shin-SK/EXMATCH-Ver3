// src/api.js
import axios from 'axios'

const BASE = import.meta.env.VITE_API_BASE || 'http://127.0.0.1:8000/api/'
if (!/\/api\/?$/.test(BASE)) console.warn('[api] VITE_API_BASE は /api/ で終わらせてください:', BASE)

export const api = axios.create({
  baseURL: BASE,
  timeout: 20000,
}) // ← withCredentials等は使わない

const KNOWN_EN_ERROR_MAP = [
  [/unable to log in with provided credentials/i, 'ユーザー名またはパスワードが正しくありません。'],
  [/request was throttled|too many requests/i, 'アクセスが集中しています。少し時間をおいてからもう一度お試しください。'],
  [/authentication credentials were not provided|invalid token/i, 'ログイン状態を確認できませんでした。再度ログインしてください。'],
  [/you do not have permission/i, 'この操作を行う権限がありません。'],
  [/^not found\.?$/i, '対象のデータが見つかりませんでした。'],
]

function normalizeServerMessage(raw) {
  if (typeof raw !== 'string') return ''
  const text = raw.trim()
  if (!text) return ''
  for (const [pattern, localized] of KNOWN_EN_ERROR_MAP) {
    if (pattern.test(text)) return localized
  }
  return text
}

/**
 * Axios / DRF エラーからユーザー向けの自然な日本語メッセージを抽出する。
 * タイムアウト・ネットワーク断・429・5xx・DRF detail / フィールドエラーに対応。
 */
export function extractApiError(err, fallback = '通信に失敗しました。時間をおいて再度お試しください。') {
  if (!err) return fallback

  if (err?.code === 'ECONNABORTED' || /timeout/i.test(String(err?.message || ''))) {
    return '通信がタイムアウトしました。通信環境をご確認のうえ、もう一度お試しください。'
  }

  const res = err?.response
  if (!res) {
    if (err?.isAxiosError || err?.code === 'ERR_NETWORK' || err?.request) {
      return 'ネットワークに接続できませんでした。通信環境をご確認のうえ、もう一度お試しください。'
    }
    return fallback
  }

  const status = res.status
  if (status === 429) {
    return 'アクセスが集中しています。少し時間をおいてからもう一度お試しください。'
  }
  if (status === 503) {
    return '現在メンテナンス中、または一時的にご利用いただけません。時間をおいてお試しください。'
  }
  if (status >= 500) {
    return 'サーバーで一時的なエラーが発生しました。時間をおいて再度お試しください。'
  }

  const data = res.data
  if (typeof data === 'string') {
    const trimmed = data.trim()
    if (trimmed && !trimmed.startsWith('<')) {
      return normalizeServerMessage(trimmed) || fallback
    }
    return fallback
  }

  if (data && typeof data === 'object' && !Array.isArray(data)) {
    const directCandidates = [
      data.detail,
      Array.isArray(data.non_field_errors) ? data.non_field_errors[0] : data.non_field_errors,
      data.error,
      data.message,
    ]
    for (const candidate of directCandidates) {
      const msg = normalizeServerMessage(candidate)
      if (msg) return msg
    }

    const skipKeys = new Set(['code', 'detail_code', 'status'])
    for (const [key, val] of Object.entries(data)) {
      if (skipKeys.has(key)) continue
      const first = Array.isArray(val) ? val[0] : val
      const msg = normalizeServerMessage(first)
      if (msg) return msg
    }
  }

  return fallback
}



api.interceptors.request.use(cfg => {
  const t = localStorage.getItem('token')
  cfg.headers = cfg.headers || {}
  if (t) cfg.headers.Authorization = `Token ${t}`
  return cfg
})

// 期限切れでログイン画面へ

let authRedirectInProgress = false
let unauthorizedHandler = null

export function setUnauthorizedHandler(fn) {
  unauthorizedHandler = typeof fn === 'function' ? fn : null
}

api.interceptors.response.use(
  r => r,
  err => {
    const st = err?.response?.status
    const sentToken = err.config?.headers?.Authorization
    const currentToken = localStorage.getItem('token')
    if (st === 401 && currentToken && sentToken === `Token ${currentToken}`) {
      // 失効・不正トークンは即破棄し、未読ポーリングとストアを安全に停止
      localStorage.removeItem('token')
      delete api.defaults.headers.common.Authorization
      try {
        unauthorizedHandler?.()
      } catch {
        // クリーンアップ例外でログイン遷移を妨げない
      }

      // 今いる場所を next に積んでログインへ
      const here = window.location.pathname + window.location.search
      if (!authRedirectInProgress && window.location.pathname !== '/login') {
        authRedirectInProgress = true
        window.location.assign(`/login?next=${encodeURIComponent(here)}`)
      }
    }
    return Promise.reject(err)
  }
)


/* ───────── API wrappers ───────── */
export const fetchMe              = () => api.get('me/').then(r => r.data)
export const fetchMatches         = (page=1, extra={}) => api.get('matches/',        { params:{ page, ...extra } }).then(r => r.data)
export const fetchLikesReceived   = (page=1) => api.get('likes/received/', { params:{ page } }).then(r => r.data)
export const fetchProfileFields   = () => api.get('profile-fields/').then(r => r.data)
export const fetchMyCustomFields  = () => api.get('me/custom-fields/').then(r => r.data)
export const fetchChats           = (page=1) => api.get('chats/', { params:{ page } }).then(r => r.data)

export const fetchMessages = (userId, params = {}) => api
  .get(`chats/${userId}/messages/`, { params })
  .then(r => r.data)

export const fetchUnread          = () => api.get('notifications/unread/').then(r => r.data)


export const listify = (d) => Array.isArray(d) ? d : (d?.results || d?.items || d?.data || []);

export const fetchChatThreads = () =>
  api.get('chats/').then(res => listify(res.data));

export const sendMessage = (userId, body) =>
  api.post(`chats/${userId}/messages/`, { text: body })
    .then(r => r.data)
    .catch(err => {
      const data = err.response?.data || {};
      const status = err.response?.status;
      if (status === 403 && data.detail_code) {
        const e = new Error(data.detail || 'Forbidden');
        e.detail_code = data.detail_code;
        e.status = status;
        throw e;
      }
      if (status === 400 && data.detail_code) {
        const e = new Error(data.detail || 'Bad Request');
        e.detail_code = data.detail_code;
        e.status = status;
        throw e;
      }
      throw err;
    });

export const markAllNotificationsRead = () =>
  api.post('notifications/read-all/').then(r => r.data).catch(() => ({}));

export const fetchChatUnreadMap = () =>
  api.get('chats/unread-map/').then(r => r.data)

export const readChatThread = (userId) =>
  api.post(`chats/${userId}/read/`).then(r => r.data)

export const likeUser = (userId) =>
  api.post('like/', { user_id: Number(userId) }).then(r => r.data)

export const unmatchUser = (userId) =>
  api.post(`unmatch/${Number(userId)}/`).then(r => r.data)


export const fetchFootprints = (page=1) =>
  api.get('footprints/', { params:{ page } }).then(r => r.data)

export const fetchLikesSent = (page=1, extra={}) =>
  api.get('likes/sent/', { params:{ page, ...extra } }).then(r => r.data)


export const fetchProfile = (userId) =>
  api.get(`profiles/${Number(userId)}/`).then(r => r.data)

export const toggleBlock = (userId) =>
  api.post(`block/${Number(userId)}/toggle/`).then(r => r.data)

export const createReport = (reported_id, reason, comment='', anonymous=false) =>
  api.post('reports/', { reported_id: Number(reported_id), reason, comment, anonymous }).then(r => r.data)

export const touchFootprint = (userId) =>
  api.post(`footprints/${Number(userId)}/touch/`).then(r => r.data)

export const fetchProfiles = (params = {}, page = 1) =>
  api.get('profiles/', { params: { ...params, page } }).then(r => r.data)


// === 既存の下あたりに追記 ===

// 固定プロフィール更新
export const updateMe = (payload) =>
  api.patch('me/', payload).then(r => r.data)

// 退会（アカウント削除・ソフトデリート）
export const deactivateMe = () =>
  api.post('me/deactivate/').then(r => r.data)

// カスタム項目（動的フィールド）更新
export const updateMyCustomFields = (values) =>
  api.patch('me/custom-fields/', values).then(r => r.data)

// アバター（後方互換）
export const uploadAvatar = (file) => {
  const fd = new FormData()
  fd.append('image', file)
  return api.post('me/avatar/', fd, { headers:{ 'Content-Type':'multipart/form-data' }})
           .then(r => r.data)
}
export const deleteAvatar = () =>
  api.delete('me/avatar/').then(r => r.data)

// プロフィール画像（複数枚）
export const fetchMyPhotos = () =>
  api.get('me/photos/').then(r => r.data)

export const uploadPhoto = (file) => {
  const fd = new FormData()
  fd.append('image', file)
  return api.post('me/photos/', fd, { headers:{ 'Content-Type':'multipart/form-data' }})
           .then(r => r.data)
}

export const deletePhoto = (photoId) =>
  api.delete(`me/photos/${photoId}/`).then(r => r.data)

export const reorderPhotos = (orderedIds) =>
  api.post('me/photos/reorder/', { ordered_ids: orderedIds }).then(r => r.data)

// 本人確認（提出一覧・提出・削除）
export const listVerifications = (params={}) =>
  api.get('verifications/', { params }).then(r => r.data)

export const uploadVerification = (docType, file) => {
  const fd = new FormData()
  fd.append('doc_type', docType)
  fd.append('image', file)
  return api.post('verifications/', fd, { headers:{ 'Content-Type':'multipart/form-data' }})
           .then(r => r.data)
}
export const deleteVerification = (pk) =>
  api.delete(`verifications/${pk}/`).then(r => r.data)


// ---- 決済 ----
export const fetchCheckoutOffer = () =>
  api.get('payments/checkout/').then(r => r.data)
export const createCheckout = (payload) =>
  api.post('payments/checkout/', payload).then(r => r.data)

export const sendContact = (payload) =>
  api.post('contact/', payload).then(r => r.data)


export const register = ({ username, email, password1, password2 }) =>
  api.post('auth/registration/', { username, email, password1, password2 })
     .then(r => r.data)

export const lightRegister = (payload) =>
  api.post('auth/light-register/', payload).then(r => r.data)


export const fetchRecommendations = () =>
  api.get('recommendations/').then(r => r.data?.items ?? [])

/* ── 開発用: 健全性チェック ── */
export function __apiCheck() {
  const tests = [
    ['me',               fetchMe()],
    ['matches',          fetchMatches(1)],
    ['likes/received',   fetchLikesReceived(1)],
    ['profile-fields',   fetchProfileFields()],
    ['me/custom-fields', fetchMyCustomFields()],
  ].map(([name, p]) =>
    p.then(() => ({ name, ok:true }))
     .catch(e => ({ name, ok:false, status:e?.response?.status, data:e?.response?.data }))
  )
  return Promise.all(tests).then(rows => { console.table(rows); return rows })
}

if (import.meta.env.DEV) {
  window.__apiCheck = __apiCheck
}
