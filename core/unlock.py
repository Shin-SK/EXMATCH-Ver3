# core/unlock.py
"""
段階的機能解放（Progressive Unlock）の単一の真実（Single Source of Truth）。

ステージ定義:
- Lv0: ライト登録直後（閲覧・いいね可／写真ブラー／メッセージ・プラスプロフ未解放）
- Lv1: 基本プロフィール完了（閲覧・いいね可／本人確認待ち）
- Lv2: 本人確認承認済み（写真鮮明化・メッセージ送信・プラスプロフィール解放）
"""
from core.models import VerificationSubmission

IDENTIFY_STATUS_NONE = "none"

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


def is_photo_blurred_for_viewer(request, target_user_id) -> bool:
    """
    他会員の写真をブラー表示すべきか（fail-closed）。
    - 本人プロフィール閲覧時は常に False
    - 閲覧者が Lv2（is_verified）なら False、それ以外は True
    """
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated and target_user_id == user.id:
        return False
    return not viewer_is_verified(request)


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

    return {
        "stage": stage,
        "basic_profile_complete": basic_complete,
        "is_verified": verified,
        "identify_status": status,
        "missing_basic_fields": missing,
        "capabilities": {
            "can_browse": True,
            "can_like": True,
            "can_message": verified,
            "can_view_clear_photos": verified,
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
            "description": "鮮明な身分証明書を再提出いただくと、写真の鮮明表示とメッセージが解放されます。",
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
            "description": "承認が完了すると、鮮明な写真とメッセージ・プラスプロフィールが自動で解放されます。",
            "cta_to": "/profile/edit#verification",
        }
    return {
        "key": "identify",
        "label": "本人確認を完了する",
        "description": "身分証明書が承認されると、鮮明な写真とトーク・プラスプロフィールが解放されます。",
        "cta_to": "/profile/edit#verification",
    }
