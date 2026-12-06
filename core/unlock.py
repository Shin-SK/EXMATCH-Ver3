# core/unlock.py
"""
段階的機能解放（Progressive Unlock）および信頼ランク（Trust Tier）の単一の真実（Single Source of Truth）。

ユーザー確定方針:
- ログイン後の写真は最初から鮮明表示（`can_view_clear_photos = True` / `viewer_photo_blurred = False`）。
  将来「会員任意の本人確認済み限定ぼかしトグル」を追加できる構造を維持。
- 未確認ユーザー（!is_verified）の検索一覧閲覧は最大 `UNVERIFIED_MAX_SEARCH_PAGE` ページ（60件）までとし、
  大量スクレイピングを防止しつつ初期体験を損なわない。

ステージ定義:
- Lv0: ライト登録直後（鮮明写真閲覧・いいね可／メッセージ・プラスプロフ未解放）
- Lv1: 基本プロフィール完了（本人確認待ち）
- Lv2: 本人確認承認済み（メッセージ送信・プラスプロフィール・無制限検索閲覧を解放）

信頼ランク（Trust Tier）定義:
- gold : 基本プロフ完了 ＋ LCIQスコア登録 ＋ 本人確認(identify)承認 ＋ 独身証明(single)承認
- coral: 基本プロフ完了 ＋ LCIQスコア登録 ＋ 本人確認(identify)承認
- navy : 基本プロフ完了
- none : それ以外
"""
from core.models import VerificationSubmission

IDENTIFY_STATUS_NONE = "none"

# Lv0/Lv1 未確認ユーザーの /api/profiles/ 検索ページ上限（20件/頁 × 3頁 = 60件）
UNVERIFIED_MAX_SEARCH_PAGE = 3

TRUST_TIER_NONE = "none"
TRUST_TIER_NAVY = "navy"
TRUST_TIER_CORAL = "coral"
TRUST_TIER_GOLD = "gold"

TRUST_LABELS = {
    TRUST_TIER_NONE: "",
    TRUST_TIER_NAVY: "プロフィール入力済",
    TRUST_TIER_CORAL: "LCIQ・本人確認済",
    TRUST_TIER_GOLD: "独身証明・フル確認済",
}

# 将来の条件調整はここを1行変更するだけで全APIへ反映される
BASIC_PROFILE_REQUIRED_FIELDS = (
    "nickname",
    "gender",
    "date_of_birth",
    "main_area",
    "bio",
)


def _prefetched(instance, name):
    """prefetch_related 済みなら一覧を、未取得なら None を返す。"""
    return getattr(instance, "_prefetched_objects_cache", {}).get(name)


def approved_doc_types_for(user) -> set[str]:
    """
    承認済み書類の doc_type 集合を返す。
    `verifications` が prefetch 済みなら DB クエリを発行しない（N+1防止）。
    """
    if user is None or not getattr(user, "is_authenticated", True):
        return set()
    approved = VerificationSubmission.Status.APPROVED
    rows = _prefetched(user, "verifications")
    if rows is not None:
        return {v.doc_type for v in rows if v.status == approved}
    return set(
        user.verifications.filter(status=approved).values_list("doc_type", flat=True)
    )


def identify_status_for(user) -> str:
    """
    最新の身分証明書（identify）提出の審査状態を返す:
    "none" | "pending" | "approved" | "rejected"。
    `verifications` が prefetch 済みなら DB クエリを発行しない。
    """
    if user is None or not getattr(user, "is_authenticated", True):
        return IDENTIFY_STATUS_NONE
    identify = VerificationSubmission.DocType.IDENTIFY
    rows = _prefetched(user, "verifications")
    if rows is not None:
        rows = sorted(
            (v for v in rows if v.doc_type == identify),
            key=lambda v: v.submitted_at,
            reverse=True,
        )
        status = rows[0].status if rows else None
    else:
        status = (
            user.verifications.filter(doc_type=identify)
            .order_by("-submitted_at")
            .values_list("status", flat=True)
            .first()
        )
    return status or IDENTIFY_STATUS_NONE


def is_user_verified(user) -> bool:
    """身分証明書（identify）が承認済みか。`UserProfile.is_verified` と同一の正本。"""
    return identify_status_for(user) == VerificationSubmission.Status.APPROVED


def viewer_is_verified(request) -> bool:
    """
    閲覧者の本人確認状態をリクエスト単位でキャッシュして返す。
    一覧シリアライズ時の N+1 を防止する。
    """
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return False
    cached = getattr(request, "_exm_viewer_is_verified", None)
    if cached is None:
        cached = is_user_verified(user)
        request._exm_viewer_is_verified = cached
    return cached


def is_photo_blurred_for_viewer(request, target_user_id, *, target_profile=None) -> bool:
    """
    他会員の写真をブラー表示すべきか。
    - 未認証リクエストは fail-closed で True
    - ログイン済み会員にはデフォルトで鮮明表示（False）
    - 将来 `target_profile` に「本人確認済みのみ鮮明公開」トグルを追加する場合はここで1行判定する
    """
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return True
    if target_user_id == user.id:
        return False
    if target_profile is not None and getattr(target_profile, "blur_for_unverified", False):
        return not viewer_is_verified(request)
    return False


def missing_basic_profile_fields(profile) -> list[str]:
    """BASIC_PROFILE_REQUIRED_FIELDS のうち未入力のフィールド名リストを返す。"""
    if profile is None:
        return list(BASIC_PROFILE_REQUIRED_FIELDS)
    missing = []
    for field_name in BASIC_PROFILE_REQUIRED_FIELDS:
        val = getattr(profile, field_name, None)
        if val is None or (isinstance(val, str) and not val.strip()):
            missing.append(field_name)
    return missing


def build_trust_summary(user, profile=None, *, approved_docs: set[str] | None = None) -> dict:
    """
    信頼ランク（trust_tier / trust_label / trust_next_hint）を構築する単一の真実。
    - 他会員ペイロードには trust_tier と trust_label のみ返す（pending/rejected 等は非露出）。
    - prefetch 済みの `verifications` を再利用するため N+1 を起こさない。
    """
    if profile is None and user is not None:
        profile = getattr(user, "userprofile", None)

    basic_complete = len(missing_basic_profile_fields(profile)) == 0
    has_lciq = bool(profile and profile.lciq_score)

    if not basic_complete:
        return {
            "trust_tier": TRUST_TIER_NONE,
            "trust_label": TRUST_LABELS[TRUST_TIER_NONE],
            "trust_next_hint": "基本プロフィールを完成させるとネイビーランクにアップします。",
        }

    docs = approved_docs if approved_docs is not None else approved_doc_types_for(user)
    identify_ok = VerificationSubmission.DocType.IDENTIFY in docs
    single_ok = VerificationSubmission.DocType.SINGLE in docs

    if has_lciq and identify_ok and single_ok:
        return {
            "trust_tier": TRUST_TIER_GOLD,
            "trust_label": TRUST_LABELS[TRUST_TIER_GOLD],
            "trust_next_hint": None,
        }

    if has_lciq and identify_ok:
        return {
            "trust_tier": TRUST_TIER_CORAL,
            "trust_label": TRUST_LABELS[TRUST_TIER_CORAL],
            "trust_next_hint": "独身証明書が承認されるとゴールドランク（フル確認済）になります。",
        }

    missing_for_coral = []
    if not has_lciq:
        missing_for_coral.append("LCIQスコア登録")
    if not identify_ok:
        missing_for_coral.append("本人確認の承認")
    hint = f"{'・'.join(missing_for_coral)}を完了するとコーラルランクにアップします。"
    return {
        "trust_tier": TRUST_TIER_NAVY,
        "trust_label": TRUST_LABELS[TRUST_TIER_NAVY],
        "trust_next_hint": hint,
    }


def build_unlock_state(user, profile=None, *, identify_status: str | None = None) -> dict:
    """
    /api/me/ の `unlock` ペイロードを構築する（サーバー権威の単一の真実）。
    """
    if profile is None and user is not None:
        profile = getattr(user, "userprofile", None)

    status = identify_status if identify_status is not None else identify_status_for(user)
    verified = status == VerificationSubmission.Status.APPROVED

    missing = missing_basic_profile_fields(profile)
    basic_complete = len(missing) == 0

    if verified:
        stage = 2
    elif basic_complete:
        stage = 1
    else:
        stage = 0

    next_step = _resolve_next_step(
        verified=verified,
        basic_complete=basic_complete,
        identify_status=status,
    )
    trust = build_trust_summary(user, profile=profile)

    return {
        "stage": stage,
        "basic_profile_complete": basic_complete,
        "is_verified": verified,
        "identify_status": status,
        "missing_basic_fields": missing,
        "trust_tier": trust["trust_tier"],
        "trust_next_hint": trust["trust_next_hint"],
        "capabilities": {
            "can_browse": True,
            "can_like": True,
            "can_message": verified,
            "can_view_clear_photos": True,
            "can_view_plus_profile": verified,
        },
        "next_step": next_step,
    }


def _resolve_next_step(*, verified: bool, basic_complete: bool, identify_status: str) -> dict | None:
    if verified:
        return None
    if identify_status == VerificationSubmission.Status.REJECTED:
        return {
            "key": "identify_rejected",
            "label": "本人確認書類を再提出する",
            "description": "鮮明な身分証明書を再提出いただくと、メッセージ送信とプラスプロフィールが解放されます。",
            "cta_to": "/profile/edit#verification",
        }
    if not basic_complete:
        return {
            "key": "basic_profile",
            "label": "基本プロフィールを完成させる",
            "description": "生年月日・居住地・自己紹介を入力すると、お相手から安心されやすくなります。",
            "cta_to": "/profile/edit",
        }
    if identify_status == VerificationSubmission.Status.PENDING:
        return {
            "key": "identify_pending",
            "label": "本人確認を審査中です",
            "description": "承認が完了すると、メッセージ送信とプラスプロフィールが自動で解放されます。",
            "cta_to": "/profile/edit#verification",
        }
    return {
        "key": "identify",
        "label": "本人確認を完了する",
        "description": "身分証明書が承認されると、メッセージ送信とプラスプロフィールが解放されます。",
        "cta_to": "/profile/edit#verification",
    }
