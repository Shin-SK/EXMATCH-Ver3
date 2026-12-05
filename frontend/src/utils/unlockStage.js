// frontend/src/utils/unlockStage.js
// Progressive Unlock single source of truth (UI_GUIDE §7.1 / §7.5)
// Supports canonical /api/me/ (`is_verified`, `identify_status`) with fallback to /api/verifications/

import { computed, toValue } from 'vue'

const toList = (d) => (Array.isArray(d) ? d : (d?.results || d?.items || d?.data || []))

export const UNLOCK_STAGES = Object.freeze({
  LV0: 0, // ライト登録直後（最小情報のみ）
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
  'main_area',
  'date_of_birth',
])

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
 * Determine whether the user's basic profile is complete.
 */
export function isBasicProfileComplete(me) {
  if (!me || typeof me !== 'object') return false
  if (typeof me.is_profile_complete === 'boolean') {
    return me.is_profile_complete
  }
  return BASIC_PROFILE_KEYS.every((key) => {
    const val = me[key]
    return val != null && String(val).trim() !== ''
  })
}

/**
 * Build full progressive unlock snapshot for UI rendering & capability gating.
 */
export function getUnlockState(me, verifications = null) {
  const isProfileComplete = isBasicProfileComplete(me)
  const identifyStatus = resolveIdentifyStatus(me, verifications)
  const isVerified = resolveIsVerified(me, verifications)

  let stage = UNLOCK_STAGES.LV0
  if (isVerified) {
    stage = UNLOCK_STAGES.LV2
  } else if (isProfileComplete) {
    stage = UNLOCK_STAGES.LV1
  }

  const remainingSteps =
    stage === UNLOCK_STAGES.LV2 ? 0 : stage === UNLOCK_STAGES.LV1 ? 1 : 2

  let nextStep = null
  if (!isProfileComplete) {
    nextStep = {
      key: 'profile',
      title: '基本プロフィールを入力する',
      description: '基本情報を登録すると、相性の良いお相手が見つかりやすくなります。',
      ctaLabel: '基本プロフを入力（約1分）',
      to: { name: 'onboarding' },
      actionable: true,
    }
  } else if (!isVerified) {
    if (identifyStatus === IDENTIFY_STATUS.PENDING) {
      nextStep = {
        key: 'verify-pending',
        title: '本人確認を審査中です',
        description: '承認が完了すると、鮮明な写真の閲覧とメッセージ送信が自動で解放されます。',
        ctaLabel: '提出状況を確認する',
        to: { name: 'profile-edit', hash: '#verification' },
        actionable: false,
      }
    } else if (identifyStatus === IDENTIFY_STATUS.REJECTED) {
      nextStep = {
        key: 'verify-rejected',
        title: '本人確認書類を再提出してください',
        description: '鮮明な書類画像を再提出いただくと、写真の鮮明表示とトークが解放されます。',
        ctaLabel: '本人確認書類を再提出する',
        to: { name: 'profile-edit', hash: '#verification' },
        actionable: true,
      }
    } else {
      nextStep = {
        key: 'verify',
        title: '本人確認を完了する',
        description: '本人確認を完了すると、鮮明な写真とトーク・プラスプロフィールが解放されます。',
        ctaLabel: '本人確認書類を提出する',
        to: { name: 'profile-edit', hash: '#verification' },
        actionable: true,
      }
    }
  }

  return {
    stage,
    stageCode: `Lv${stage}`,
    isProfileComplete,
    isVerified,
    identifyStatus,
    capabilities: {
      viewClearPhotos: isVerified,
      sendMessage: isVerified,
      viewPlusProfile: isVerified,
      likeUsers: Boolean(me),
    },
    shouldBlurPhotos: !isVerified,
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
