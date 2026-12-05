// frontend/src/utils/unlockStage.js
// Progressive Unlock single source of truth (UI_GUIDE §7.1 / §7.5)
// Prefers server-authoritative /api/me/ (`me.unlock`) with safe fallback to legacy fields / verifications list

import { computed, toValue } from 'vue'

const toList = (d) => (Array.isArray(d) ? d : (d?.results || d?.items || d?.data || []))

export const UNLOCK_STAGES = Object.freeze({
  LV0: 0, // ライト登録直後（最小情報のみ・すぐ閲覧＆いいね可能）
  LV1: 1, // 基本プロフィール完了
  LV2: 2, // 本人確認承認済み（写真鮮明化・トーク・プラスプロフィール解放）
})

export const IDENTIFY_STATUS = Object.freeze({
  NONE: 'none',
  PENDING: 'pending',
  APPROVED: 'approved',
  REJECTED: 'rejected',
})

const VALID_IDENTIFY_STATUSES = new Set(Object.values(IDENTIFY_STATUS))

export const BASIC_PROFILE_KEYS = Object.freeze([
  'nickname',
  'gender',
  'date_of_birth',
  'main_area',
  'bio',
])

export const BASIC_FIELD_LABELS = Object.freeze({
  nickname: 'ニックネーム',
  gender: '性別',
  date_of_birth: '生年月日',
  main_area: '居住地',
  bio: '自己紹介',
  sexual_object_pref: 'お相手の希望性別',
  lciq_score: 'LCIQスコア',
})

export function formatMissingBasicFields(keys = []) {
  if (!Array.isArray(keys)) return []
  return keys.map((k) => BASIC_FIELD_LABELS[k] || String(k)).filter(Boolean)
}

function pickLatestIdentifyRecord(verifications) {
  const rows = toList(verifications).filter((r) => r?.doc_type === 'identify')
  if (!rows.length) return null

  const approved = rows.find((r) => r?.status === IDENTIFY_STATUS.APPROVED)
  if (approved) return approved

  const sorted = [...rows].sort((a, b) => {
    const rawA = a?.submitted_at || a?.created_at
    const rawB = b?.submitted_at || b?.created_at
    const tA = rawA ? Date.parse(rawA) : 0
    const tB = rawB ? Date.parse(rawB) : 0
    if (tA !== tB) return tB - tA
    return Number(b?.id || 0) - Number(a?.id || 0)
  })
  return sorted[0] || null
}

/**
 * Resolve canonical identity verification status:
 * 'none' | 'pending' | 'approved' | 'rejected'
 */
export function resolveIdentifyStatus(me, verifications = null) {
  const unlockStatus = me?.unlock?.identify_status
  if (typeof unlockStatus === 'string' && VALID_IDENTIFY_STATUSES.has(unlockStatus)) {
    return unlockStatus
  }

  const apiStatus = me?.identify_status
  if (typeof apiStatus === 'string' && VALID_IDENTIFY_STATUSES.has(apiStatus)) {
    return apiStatus
  }

  if (verifications != null) {
    const latest = pickLatestIdentifyRecord(verifications)
    if (latest && VALID_IDENTIFY_STATUSES.has(latest.status)) {
      return latest.status
    }
    return IDENTIFY_STATUS.NONE
  }

  if (typeof me?.unlock?.is_verified === 'boolean') {
    return me.unlock.is_verified ? IDENTIFY_STATUS.APPROVED : IDENTIFY_STATUS.NONE
  }

  if (typeof me?.is_verified === 'boolean') {
    return me.is_verified ? IDENTIFY_STATUS.APPROVED : IDENTIFY_STATUS.NONE
  }

  if (me?.id_doc_verified) {
    return IDENTIFY_STATUS.APPROVED
  }

  return IDENTIFY_STATUS.NONE
}

/**
 * Resolve whether identity verification is canonically approved.
 */
export function resolveIsVerified(me, verifications = null) {
  if (typeof me?.unlock?.is_verified === 'boolean') {
    return me.unlock.is_verified
  }
  if (typeof me?.is_verified === 'boolean') {
    return me.is_verified
  }
  if (verifications != null) {
    return resolveIdentifyStatus(me, verifications) === IDENTIFY_STATUS.APPROVED
  }
  if (typeof me?.identify_status === 'string' && VALID_IDENTIFY_STATUSES.has(me.identify_status)) {
    return me.identify_status === IDENTIFY_STATUS.APPROVED
  }
  return Boolean(me?.id_doc_verified)
}

/**
 * Return missing required basic profile field keys.
 */
export function getMissingBasicFields(me) {
  if (Array.isArray(me?.unlock?.missing_basic_fields)) {
    return [...me.unlock.missing_basic_fields]
  }
  if (!me || typeof me !== 'object') return [...BASIC_PROFILE_KEYS]
  return BASIC_PROFILE_KEYS.filter((key) => {
    const val = me[key]
    return val == null || String(val).trim() === ''
  })
}

/**
 * Determine whether the user's basic profile is complete.
 */
export function isBasicProfileComplete(me) {
  if (!me || typeof me !== 'object') return false
  if (typeof me?.unlock?.basic_profile_complete === 'boolean') {
    return me.unlock.basic_profile_complete
  }
  if (typeof me.is_profile_complete === 'boolean') {
    return me.is_profile_complete
  }
  return getMissingBasicFields(me).length === 0
}

function normalizeServerNextStep(serverNext) {
  if (!serverNext || typeof serverNext !== 'object') return null
  const key = serverNext.key || 'identify'
  const ctaByKey = {
    basic_profile: '基本プロフィールを入力する',
    identify: '本人確認書類を提出する',
    identify_pending: '提出状況を確認する',
    identify_rejected: '本人確認書類を再提出する',
  }
  const to = serverNext.cta_to || (key === 'basic_profile' ? '/profile/edit' : '/profile/edit#verification')
  return {
    key,
    label: serverNext.label || ctaByKey[key] || '',
    title: serverNext.label || ctaByKey[key] || '',
    description: serverNext.description || '',
    ctaLabel: ctaByKey[key] || serverNext.label || '次へ進む',
    cta_to: to,
    to,
    actionable: key !== 'identify_pending',
  }
}

/**
 * Build full progressive unlock snapshot for UI rendering & capability gating.
 * Prefers server-authoritative `me.unlock` when present.
 */
export function getUnlockState(me, verifications = null) {
  const serverUnlock = me?.unlock && typeof me.unlock === 'object' ? me.unlock : null

  const basicProfileComplete = isBasicProfileComplete(me)
  const identifyStatus = resolveIdentifyStatus(me, verifications)
  const isVerified = resolveIsVerified(me, verifications)
  const missingBasicFields = getMissingBasicFields(me)
  const missingBasicFieldLabels = formatMissingBasicFields(missingBasicFields)

  let stage = UNLOCK_STAGES.LV0
  if (serverUnlock && typeof serverUnlock.stage === 'number') {
    stage = serverUnlock.stage
  } else if (isVerified) {
    stage = UNLOCK_STAGES.LV2
  } else if (basicProfileComplete) {
    stage = UNLOCK_STAGES.LV1
  }

  const remainingSteps =
    stage >= UNLOCK_STAGES.LV2 ? 0 : stage === UNLOCK_STAGES.LV1 ? 1 : 2

  let nextStep = null
  if (serverUnlock) {
    nextStep = normalizeServerNextStep(serverUnlock.next_step)
  } else if (!basicProfileComplete) {
    nextStep = {
      key: 'basic_profile',
      label: '基本プロフィールを入力する',
      title: '基本プロフィールを入力する',
      description: '生年月日・居住地・自己紹介を入力すると、相性の良いお相手と出会いやすくなります。',
      ctaLabel: '基本プロフィールを入力する',
      cta_to: '/profile/edit',
      to: '/profile/edit',
      actionable: true,
    }
  } else if (!isVerified) {
    if (identifyStatus === IDENTIFY_STATUS.PENDING) {
      nextStep = {
        key: 'identify_pending',
        label: '本人確認を審査中です',
        title: '本人確認を審査中です',
        description: '承認が完了すると、鮮明な写真の閲覧とメッセージ送信が自動で解放されます。',
        ctaLabel: '提出状況を確認する',
        cta_to: '/profile/edit#verification',
        to: '/profile/edit#verification',
        actionable: false,
      }
    } else if (identifyStatus === IDENTIFY_STATUS.REJECTED) {
      nextStep = {
        key: 'identify_rejected',
        label: '本人確認書類を再提出してください',
        title: '本人確認書類を再提出してください',
        description: '鮮明な書類画像を再提出いただくと、写真の鮮明表示とトークが解放されます。',
        ctaLabel: '本人確認書類を再提出する',
        cta_to: '/profile/edit#verification',
        to: '/profile/edit#verification',
        actionable: true,
      }
    } else {
      nextStep = {
        key: 'identify',
        label: '本人確認を完了する',
        title: '本人確認を完了する',
        description: '本人確認を完了すると、鮮明な写真とトーク・プラスプロフィールが解放されます。',
        ctaLabel: '本人確認書類を提出する',
        cta_to: '/profile/edit#verification',
        to: '/profile/edit#verification',
        actionable: true,
      }
    }
  }

  const serverCaps = serverUnlock?.capabilities || {}
  const canBrowse = typeof serverCaps.can_browse === 'boolean' ? serverCaps.can_browse : Boolean(me)
  const canLike = typeof serverCaps.can_like === 'boolean' ? serverCaps.can_like : Boolean(me)
  const canMessage = typeof serverCaps.can_message === 'boolean' ? serverCaps.can_message : isVerified
  const canViewClearPhotos =
    typeof serverCaps.can_view_clear_photos === 'boolean' ? serverCaps.can_view_clear_photos : isVerified
  const canViewPlusProfile =
    typeof serverCaps.can_view_plus_profile === 'boolean' ? serverCaps.can_view_plus_profile : isVerified

  return {
    stage,
    stageCode: `Lv${stage}`,
    basicProfileComplete,
    isProfileComplete: basicProfileComplete,
    isVerified,
    identifyStatus,
    missingBasicFields,
    missingBasicFieldLabels,
    capabilities: {
      viewClearPhotos: canViewClearPhotos,
      sendMessage: canMessage,
      viewPlusProfile: canViewPlusProfile,
      likeUsers: canLike,
      can_browse: canBrowse,
      can_like: canLike,
      can_message: canMessage,
      can_view_clear_photos: canViewClearPhotos,
      can_view_plus_profile: canViewPlusProfile,
    },
    shouldBlurPhotos: !canViewClearPhotos,
    remainingSteps,
    nextStep,
  }
}

/**
 * Determine whether a target user's photo should be rendered blurred.
 * Prefers server-provided `profile.viewer_photo_blurred` when available.
 */
export function shouldBlurProfilePhoto(profile, viewerMe = null, verifications = null) {
  if (typeof profile?.viewer_photo_blurred === 'boolean') {
    return profile.viewer_photo_blurred
  }
  if (viewerMe?.id != null && profile?.id != null && Number(viewerMe.id) === Number(profile.id)) {
    return false
  }
  return !resolveIsVerified(viewerMe, verifications)
}

/**
 * Reactive Vue composable wrapping `getUnlockState`.
 */
export function useUnlockState(meSource, verificationsSource = null) {
  return computed(() => getUnlockState(toValue(meSource), toValue(verificationsSource)))
}
