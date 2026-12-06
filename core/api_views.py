# core/api_views.py
from datetime import date, timedelta
from io import BytesIO
from uuid import uuid4

from allauth.account.models import EmailAddress

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.db import connection, transaction, IntegrityError
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db.models import Count
from django.contrib.contenttypes.models import ContentType
from notifications.models import Notification
from math import cos, isfinite, radians
from django.db.models import F, Value, Case, When, IntegerField, Max
from django.db.models.functions import Abs, Power

from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.pagination import PageNumberPagination
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models import Exists, Subquery, OuterRef

# ── ファイルアップロード バリデーション ──
from PIL import Image, ImageOps, UnidentifiedImageError

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}
MAX_UPLOAD_SIZE = 10 * 1024 * 1024  # 10 MB（スマホ高画質対応）
MAX_IMAGE_PIXELS = 24_000_000
MAX_PUBLIC_IMAGE_DIM = 1600
MAX_PHOTOS = 5
MAX_CUSTOM_FIELD_VALUE_LEN = 1000
MAX_RECOMMENDATION_CANDIDATES = 500


def _validate_image(f):
    """画像ファイルのサイズ・MIMEタイプ・Pillow実画像バイナリを検証。問題があれば Response を返す。"""
    if getattr(f, "size", 0) <= 0:
        return Response(
            {"detail": "空のファイルはアップロードできません", "code": "INVALID_IMAGE"},
            status=400,
        )
    if f.size > MAX_UPLOAD_SIZE:
        return Response(
            {
                "detail": f"ファイルサイズは{MAX_UPLOAD_SIZE // (1024*1024)}MB以下にしてください",
                "code": "FILE_TOO_LARGE",
            },
            status=400,
        )
    if getattr(f, "content_type", None) not in ALLOWED_IMAGE_TYPES:
        return Response(
            {"detail": "JPEG / PNG / WebP のみアップロード可能です", "code": "INVALID_MIME"},
            status=400,
        )
    try:
        if hasattr(f, "seek"):
            f.seek(0)
        with Image.open(f) as img:
            if img.format not in ALLOWED_IMAGE_FORMATS or img.width * img.height > MAX_IMAGE_PIXELS:
                return Response(
                    {"detail": "有効な画像ファイル（JPEG / PNG / WebP）を選択してください", "code": "INVALID_IMAGE"},
                    status=400,
                )
            img.verify()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, ValueError):
        return Response(
            {"detail": "有効な画像ファイル（JPEG / PNG / WebP）を選択してください", "code": "INVALID_IMAGE"},
            status=400,
        )
    finally:
        if hasattr(f, "seek"):
            f.seek(0)
    return None


def _normalize_public_image(f):
    """公開画像（プロフィール写真・LCIQ画像等）を検証・EXIF除去・JPEG再エンコードする。"""
    err = _validate_image(f)
    if err:
        return None, err
    try:
        if hasattr(f, "seek"):
            f.seek(0)
        with Image.open(f) as src:
            img = ImageOps.exif_transpose(src).convert("RGB")
            img.thumbnail((MAX_PUBLIC_IMAGE_DIM, MAX_PUBLIC_IMAGE_DIM))
            buf = BytesIO()
            img.save(buf, format="JPEG", quality=88)
        return ContentFile(buf.getvalue(), name=f"{uuid4().hex}.jpg"), None
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, ValueError):
        return None, Response(
            {"detail": "有効な画像ファイル（JPEG / PNG / WebP）を選択してください", "code": "INVALID_IMAGE"},
            status=400,
        )


def _delete_storage_files(targets):
    """トランザクションコミット後に複数ストレージファイルを安全に削除する。"""
    seen = set()
    for storage, name in targets:
        if not name or name in seen:
            continue
        seen.add(name)
        try:
            storage.delete(name)
        except Exception:
            pass
from .models import (UserProfile, ProfilePhoto, Match, Message, Block, Footprint, VerificationSubmission, ProfileField, ProfileFieldValue, Report, set_current_user,
                     VerificationDocument,
)
from .api_serializers import (ProfileSerializer, MeSerializer, LightRegisterSerializer, PublicProfileSerializer, ProfileUpdateSerializer, ProfilePhotoSerializer, MatchSerializer, MessageSerializer, LikeReceivedSerializer, LikeSentSerializer, FootprintSerializer, UserBriefSerializer, ReportSerializer, VerificationSubmissionSerializer, ProfileFieldSerializer,
)
from .verification_images import normalize_verification_image
from .compat import compat_percent, compat_summary, load_global_rules, score_candidate
from .unlock import UNVERIFIED_MAX_SEARCH_PAGE, viewer_is_verified
from .utils import can_view_plus_profile, contains_ng, conversation_is_blocked, lock_members, message_send_denial, register_like, toggle_member_block

User = get_user_model()


def _bad_param(detail, code="INVALID_PARAM"):
    return Response({"detail": detail, "code": code}, status=status.HTTP_400_BAD_REQUEST)


def _parse_int_param(raw, *, min_value=None, max_value=None):
    """文字列クエリパラメータを整数に変換。空文字/None は None、不正値は ValueError。"""
    if raw is None:
        return None
    s = str(raw).strip()
    if s == "":
        return None
    val = int(s)
    if (min_value is not None and val < min_value) or (max_value is not None and val > max_value):
        raise ValueError("out of range")
    return val


def _parse_float_param(raw, *, min_value=None, max_value=None, exclusive_min=False):
    """文字列クエリパラメータを有限浮動小数点数に変換。空文字/None は None、不正値/NaN/Inf は ValueError。"""
    if raw is None:
        return None
    s = str(raw).strip()
    if s == "":
        return None
    val = float(s)
    if not isfinite(val):
        raise ValueError("non-finite")
    if min_value is not None and (val <= min_value if exclusive_min else val < min_value):
        raise ValueError("below minimum")
    if max_value is not None and val > max_value:
        raise ValueError("above maximum")
    return val


def visible_profiles(viewer):
    blocked_by_viewer = Block.objects.filter(blocker=viewer).values("blocked_id")
    blocked_viewer = Block.objects.filter(blocked=viewer).values("blocker_id")
    return (UserProfile.objects.filter(user__is_active=True, deleted_at__isnull=True)
            .exclude(user_id__in=blocked_by_viewer)
            .exclude(user_id__in=blocked_viewer))


class _Base(APIView):
    permission_classes = [IsAuthenticated]
    def initial(self, request, *args, **kwargs):
        # SafeUserManager のために現在ユーザーをセット
        set_current_user(request.user)
        return super().initial(request, *args, **kwargs)


class ProfilesAPI(_Base):
    """
    GET /api/profiles/?q=&gender=&has_image=&verified=&age_min=&age_max=&area=&plan=&radius=&lat=&lon=&two_way=1
    - デフォルトで「自分の sexual_object_pref に合う相手の gender」を適用
      ※ ただし ?gender=... が指定された場合はユーザー指定を優先（デフォルト絞り込みはスキップ）
    - ?two_way=1 で「相手の sexual_object_pref も自分の gender に合う」相互条件を追加
    """
    def get(self, request):
        # ─────────────────────────────────────────────────────────────
        # 0) 入力取得 & 未本人確認ユーザーのページ上限チェック
        # ─────────────────────────────────────────────────────────────
        page_param = (request.GET.get("page") or "").strip().lower()
        is_verified_viewer = viewer_is_verified(request)
        if not is_verified_viewer and page_param.isdigit() and int(page_param) > UNVERIFIED_MAX_SEARCH_PAGE:
            return Response(
                {
                    "detail": "さらに多くのお相手を見るには本人確認を完了してください",
                    "code": "BROWSE_LIMIT_UNVERIFIED",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        q = (request.GET.get("q") or "").strip()
        gender_param = request.GET.get("gender")
        two_way = (request.GET.get("two_way") or "").lower() in ("1", "true", "yes")

        # ─────────────────────────────────────────────────────────────
        # 1) ベースQS（自分自身とブロック相手を除外）
        # ─────────────────────────────────────────────────────────────
        qs = (visible_profiles(request.user)
              .select_related("user")
              .prefetch_related("user__profile_photos", "user__verifications")
              .exclude(user=request.user)
              .annotate(
                  _verification_count=Count(
                      'user__verifications',
                      filter=Q(user__verifications__status='approved'),
                      distinct=True,
                  )
              ))

        # ─────────────────────────────────────────────────────────────
        # 2) デフォルト：自分の性指向で相手の gender を絞る
        #     - ?gender=... がある場合はユーザー指定を優先してスキップ
        # ─────────────────────────────────────────────────────────────
        if not gender_param:
            my_pref = getattr(request.user.userprofile, "sexual_object_pref", None)
            if my_pref:
                qs = qs.filter(gender=my_pref)

        # ─────────────────────────────────────────────────────────────
        # 3) 相互条件：相手の sexual_object_pref も自分の gender に合致（任意）
        #     - ?two_way=1 の時だけ適用
        # ─────────────────────────────────────────────────────────────
        if two_way:
            my_gender = getattr(request.user.userprofile, "gender", None)
            if my_gender:
                qs = qs.filter(sexual_object_pref=my_gender)

        # ─────────────────────────────────────────────────────────────
        # 4) キーワード検索（ニックネーム / 自己紹介 / 居住地）
        # ─────────────────────────────────────────────────────────────
        if q:
            qs = qs.filter(
                Q(nickname__icontains=q) |
                Q(bio__icontains=q) |
                Q(main_area__icontains=q)
            )

        # ─────────────────────────────────────────────────────────────
        # 5) 単項目フィルタ（gender/画像あり/本人確認/プラン/エリア）
        # ─────────────────────────────────────────────────────────────
        if gender_param in ("male", "female"):
            qs = qs.filter(gender=gender_param)

        if (request.GET.get("has_image") or "").lower() in ("1", "true", "yes"):
            qs = qs.filter(
                Q(profile_image__isnull=False) & ~Q(profile_image="")
                | Exists(ProfilePhoto.objects.filter(user_id=OuterRef("user_id")))
            )

        if (request.GET.get("verified") or "").lower() in ("1", "true", "yes"):
            # 正本（UserProfile.is_verified と同一判定）: identify 書類が承認済み
            qs = qs.filter(Exists(VerificationSubmission.objects.filter(
                user_id=OuterRef("user_id"),
                doc_type=VerificationSubmission.DocType.IDENTIFY,
                status=VerificationSubmission.Status.APPROVED,
            )))

        plan = request.GET.get("plan")
        if plan in ("free", "standard"):
            qs = qs.filter(plan=plan)

        area = request.GET.get("area")
        if area:
            qs = qs.filter(main_area__icontains=area)

        # LCIQ スコア帯フィルタ（0〜999）
        try:
            lciq_min = _parse_int_param(request.GET.get("lciq_min"), min_value=0, max_value=999)
            lciq_max = _parse_int_param(request.GET.get("lciq_max"), min_value=0, max_value=999)
        except ValueError:
            return _bad_param("LCIQスコアの指定が不正です")
        if lciq_min is not None:
            qs = qs.filter(lciq_score__gte=lciq_min)
        if lciq_max is not None:
            qs = qs.filter(lciq_score__lte=lciq_max)

        # ─────────────────────────────────────────────────────────────
        # 6) 年齢フィルタ（生年月日から算出）
        # ─────────────────────────────────────────────────────────────
        today = date.today()

        def years_ago(n: int):
            # 例：年齢>=n → DOB <= years_ago(n)
            y = today.year - n
            try:
                return date(y, today.month, today.day)
            except ValueError:
                # うるう日対策など
                return date(y, today.month, 28)

        try:
            age_min = _parse_int_param(request.GET.get("age_min"), min_value=0, max_value=150)
            age_max = _parse_int_param(request.GET.get("age_max"), min_value=0, max_value=150)
        except ValueError:
            return _bad_param("年齢の指定が不正です")
        if age_min is not None:
            qs = qs.filter(date_of_birth__lte=years_ago(age_min))
        if age_max is not None:
            qs = qs.filter(date_of_birth__gte=years_ago(age_max))

        # ─────────────────────────────────────────────────────────────
        # 7) 半径検索（km）
        #     - 与えられた中心座標に対してBBoxで荒く→円で厳密化→近い順
        # ─────────────────────────────────────────────────────────────
        near_sorted = False
        radius = (request.GET.get("radius") or "").strip()
        lat_s = (request.GET.get("lat") or "").strip()
        lon_s = (request.GET.get("lon") or "").strip()
        if radius or lat_s or lon_s:
            try:
                R = _parse_float_param(radius, min_value=5, max_value=20000, exclusive_min=False)
                lat0 = _parse_float_param(lat_s, min_value=-90, max_value=90)
                lon0 = _parse_float_param(lon_s, min_value=-180, max_value=180)
            except ValueError:
                return _bad_param("位置・半径パラメータが不正です（半径は5km以上で指定してください）")

            if R is not None and lat0 is not None and lon0 is not None:
                # 緯度1度 ≒ 111.32 km、経度は緯度により収縮するので cos(lat) 補正
                lat_deg = R / 111.32
                lon_coef = max(0.1, cos(radians(lat0)))
                lon_deg = R / (111.32 * lon_coef)

                # ① BBox で荒く絞る
                qs = qs.filter(
                    latitude__isnull=False, longitude__isnull=False,
                    latitude__gte=lat0 - lat_deg, latitude__lte=lat0 + lat_deg,
                    longitude__gte=lon0 - lon_deg, longitude__lte=lon0 + lon_deg,
                )

                # ② 円で厳密化 & 近い順（距離² = dlat² + (dlon*cos(lat0))²）
                qs = qs.annotate(
                    _dlat=Abs(F('latitude') - Value(lat0)),
                    _dlon=Abs((F('longitude') - Value(lon0)) * Value(lon_coef)),
                ).annotate(
                    _d2=Power(F('_dlat'), 2) + Power(F('_dlon'), 2)
                ).filter(
                    _d2__lte=(lat_deg ** 2)
                ).order_by('_d2', '-id')

                near_sorted = True

        # ─────────────────────────────────────────────────────────────
        # 8) ソート & distinct
        #     - 半径未指定時は新着順
        # ─────────────────────────────────────────────────────────────
        if not near_sorted:
            qs = qs.order_by('-id')
        qs = qs.distinct()

        # ─────────────────────────────────────────────────────────────
        # 9) ページング & レスポンス
        # ─────────────────────────────────────────────────────────────
        paginator = PageNumberPagination()
        page = paginator.paginate_queryset(qs, request)
        if not is_verified_viewer and getattr(paginator, "page", None) and paginator.page.number > UNVERIFIED_MAX_SEARCH_PAGE:
            return Response(
                {
                    "detail": "さらに多くのお相手を見るには本人確認を完了してください",
                    "code": "BROWSE_LIMIT_UNVERIFIED",
                },
                status=status.HTTP_403_FORBIDDEN,
            )
        data = PublicProfileSerializer(page, many=True, context={"request": request}).data
        return paginator.get_paginated_response(data)


class MeAPI(_Base):
    """GET/PATCH /api/me/"""
    def get(self, request):
        prof = request.user.userprofile
        return Response(MeSerializer(prof, context={"request": request}).data)

    def patch(self, request):
        prof = request.user.userprofile
        ser = ProfileUpdateSerializer(prof, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        ser.save()
        # 反映確認用にフルを返す
        return Response(MeSerializer(prof, context={"request": request}).data)


# ↓ どこでもOK：クラスを2つ追加
class LikeAPI(_Base):
    """POST /api/like/  { "user_id": 2 }"""
    throttle_scope = "like"
    def post(self, request):
        me = request.user
        try:
            target_id = int(request.data.get("user_id"))
        except (TypeError, ValueError):
            return Response({"detail": "user_idが不正です"}, status=400)
        if target_id == me.id:
            return Response({"detail": "自分にはいいねできません"}, status=400)

        target = get_object_or_404(visible_profiles(me).select_related("user"), user_id=target_id).user
        matched = register_like(me, target)
        if matched is None:
            return Response({"detail": "この相手にはいいねできません"}, status=409)

        return Response({"ok": True, "matched": matched})

class MatchesAPI(_Base):
    """GET /api/matches/?page=1&partner_id=123"""
    def get(self, request):
        me = request.user
        earlier_reverse = Match.objects.filter(
            from_user_id=OuterRef("to_user_id"), to_user_id=OuterRef("from_user_id"),
            status="matched", pk__lt=OuterRef("pk"),
        )
        qs = (Match.objects
              .select_related(
                  "from_user", "from_user__userprofile",
                  "to_user", "to_user__userprofile",
              )
              .prefetch_related(
                  "from_user__profile_photos", "to_user__profile_photos",
                  "from_user__verifications", "to_user__verifications",
              )
              .filter(status="matched").filter(~Exists(earlier_reverse))
              .filter(Q(from_user=me, to_user_id__in=visible_profiles(me).values("user_id")) |
                      Q(to_user=me, from_user_id__in=visible_profiles(me).values("user_id")))
              .order_by("-id"))
        try:
            pid = _parse_int_param(request.query_params.get("partner_id"), min_value=1)
        except ValueError:
            return _bad_param("partner_idが不正です")
        if pid is not None:
            qs = qs.filter(Q(from_user_id=pid) | Q(to_user_id=pid))

        paginator = PageNumberPagination()
        page = paginator.paginate_queryset(qs, request)
        data = MatchSerializer(page, many=True, context={"request": request}).data
        return paginator.get_paginated_response(data)


class MessagesAPI(APIView):
    permission_classes = [IsAuthenticated]
    throttle_scope = "message"

    def get(self, request, user_id):
        me = request.user
        other = User._base_manager.filter(id=user_id, is_active=True).first()
        if other is None or conversation_is_blocked(me, other):
            return Response({"detail": "ユーザーが見つかりません"}, status=404)

        try:
            after = int(request.query_params.get("after", 0))
            before = int(request.query_params.get("before", 0))
        except (TypeError, ValueError):
            return _bad_param("履歴の位置が不正です")
        if min(after, before) < 0 or max(after, before) > 2**63 - 1 or (after and before):
            return _bad_param("履歴の位置が不正です")

        messages = Message.objects.filter(
            Q(sender=me, receiver=other) | Q(sender=other, receiver=me)
        ).select_related("sender", "receiver")
        size = 50
        if after:
            rows = list(messages.filter(id__gt=after).order_by("id")[:size])
            has_older = False
        else:
            if before:
                messages = messages.filter(id__lt=before)
            latest = list(messages.order_by("-id")[:size + 1])
            rows = list(reversed(latest[:size]))
            has_older = len(latest) > size

        data = MessageSerializer(rows, many=True, context={"request": request}).data
        return Response({
            "items": data,
            "has_older": has_older,
            "send_denial": message_send_denial(me, other),
        })

    @transaction.atomic
    def post(self, request, user_id):
        me = request.user
        members = lock_members(me.pk, user_id)
        if user_id not in members or me.pk not in members:
            return Response({"detail": "ユーザーが見つかりません"}, status=404)
        other = members[user_id]
        denial = message_send_denial(me, other)
        if denial == "BLOCKED":
            return Response({"detail": "ユーザーが見つかりません"}, status=404)
        if denial:
            return Response({"detail_code": denial}, status=403)

        raw = request.data.get("text")
        txt  = "" if raw is None else str(raw).strip()
        if txt == "":
            return Response({"detail": "textは必須です", "detail_code": "REQUIRED_TEXT"}, status=400)
        if len(txt) > 2000:
            return Response({"detail": "メッセージは2000文字以内にしてください", "detail_code": "TEXT_TOO_LONG"}, status=400)

        if contains_ng(txt):
            return Response({"detail": "不適切な表現が含まれています", "detail_code": "NG_WORD"}, status=400)

        # 保存（通知など下流で落ちてもAPIは成功にしたいのでtry保護）
        try:
            m = Message.objects.create(sender=me, receiver=other, text=txt)
        except Exception as e:
            if settings.DEBUG:
                return Response(
                    {"detail": "INTERNAL_ERROR", "detail_code": "EXCEPTION", "error": f"{e.__class__.__name__}: {e}"},
                    status=500
                )
            raise

        return Response(MessageSerializer(m, context={"request": request}).data, status=201)


class BlockToggleAPI(_Base):
    """POST /api/block/<user_id>/toggle/"""
    throttle_scope = "block"
    def post(self, request, user_id):
        if request.user.pk == user_id:
            return Response({"detail": "自分自身はブロックできません"}, status=400)
        try:
            blocked = toggle_member_block(request.user.pk, user_id)
        except User.DoesNotExist:
            return Response({"detail": "ユーザーが見つかりません"}, status=404)
        return Response({"ok": True, "blocked": blocked})

    @transaction.atomic
    def delete(self, request, user_id):
        lock_members(request.user.pk, user_id)
        Block.objects.filter(blocker=request.user, blocked_id=user_id).delete()
        return Response(status=204)


# ↓ Likes受信一覧
class LikesReceivedAPI(_Base):
    """GET /api/likes/received/?page=1"""
    def get(self, request):
        me = request.user
        qs = (Match.objects
              .select_related("from_user", "from_user__userprofile")
              .prefetch_related("from_user__profile_photos", "from_user__verifications")
              .filter(to_user=me, status="like", from_user_id__in=visible_profiles(me).values("user_id"))
              .order_by("-created_at"))
        paginator = PageNumberPagination()
        page = paginator.paginate_queryset(qs, request)
        data = LikeReceivedSerializer(page, many=True, context={"request": request}).data
        return paginator.get_paginated_response(data)

# ↓ 足跡一覧
class FootprintsAPI(_Base):
    """GET /api/footprints/?page=1"""
    def get(self, request):
        me = request.user
        qs = (Footprint.objects
              .select_related("from_user", "from_user__userprofile")
              .prefetch_related("from_user__profile_photos", "from_user__verifications")
              .filter(to_user=me, from_user_id__in=visible_profiles(me).values("user_id"))
              .order_by("-created_at"))
        paginator = PageNumberPagination()
        page = paginator.paginate_queryset(qs, request)
        data = FootprintSerializer(page, many=True, context={"request": request}).data
        return paginator.get_paginated_response(data)


# --- プロフィール単体 ---
class ProfileDetailAPI(_Base):
    """GET /api/profiles/<user_id>/"""
    def get(self, request, user_id):
        profile = get_object_or_404(
            visible_profiles(request.user).select_related("user")
            .prefetch_related("user__profile_photos", "user__verifications"),
            user_id=user_id,
        )
        viewer = request.user.userprofile
        data = PublicProfileSerializer(profile, context={"request": request}).data
        # 相性（RecommendationsAPI と同じ score_candidate を再利用）。本人閲覧時は null / []
        rules = load_global_rules() if profile.user_id != request.user.id else []
        data.update(compat_summary(viewer, profile, rules))
        if can_view_plus_profile(viewer, profile):
            values = ProfileFieldValue.objects.filter(
                user_profile=profile, field__category="plus",
            ).exclude(value="").order_by("field_id").values("field__field_label", "value")
            data["plus_profile"] = [
                {"label": row["field__field_label"], "value": row["value"]} for row in values
            ]
        return Response(data)


# --- チャット一覧（相手 × 最終メッセージ） ---
class ChatThreadsAPI(_Base):
    """GET /api/chats/?page=1"""
    def get(self, request):
        me = request.user

        # 1) DB側で partner ごとの最新 message id を集約（全件Pythonループを回避）
        partner_last = list(
            Message.objects
            .filter(Q(sender=me) | Q(receiver=me))
            .annotate(partner_id=Case(
                When(sender_id=me.id, then=F('receiver_id')),
                default=F('sender_id'),
                output_field=IntegerField(),
            ))
            .filter(partner_id__in=visible_profiles(me).values("user_id"))
            .values('partner_id')
            .annotate(last_msg_id=Max('id'))
            .order_by('-last_msg_id')[:200]
        )

        # 2) 該当 message のみ select_related 付きで取得
        last_ids = [r['last_msg_id'] for r in partner_last]
        msg_by_id = {
            m.id: m for m in (
                Message.objects
                .filter(id__in=last_ids)
                .select_related('sender', 'receiver',
                                'sender__userprofile', 'receiver__userprofile')
                .prefetch_related(
                    'sender__profile_photos', 'receiver__profile_photos',
                    'sender__verifications', 'receiver__verifications',
                )
            )
        }

        items = []
        for row in partner_last:
            m = msg_by_id.get(row['last_msg_id'])
            if not m:
                continue
            partner = m.receiver if m.sender_id == me.id else m.sender
            items.append({
                "partner": UserBriefSerializer(partner, context={"request": request}).data,
                "last_message": MessageSerializer(m, context={"request": request}).data,
            })

        paginator = PageNumberPagination()
        page = paginator.paginate_queryset(items, request)
        return paginator.get_paginated_response(page)

# --- ブロック一覧（自分がブロックしている相手） ---
class BlocksAPI(_Base):
    """GET /api/blocks/?page=1"""
    def get(self, request):
        me = request.user
        qs = (Block.objects
              .select_related("blocked", "blocked__userprofile")
              .prefetch_related("blocked__profile_photos", "blocked__verifications")
              .filter(blocker=me)
              .order_by("-created_at"))

        items = [{
            "user": UserBriefSerializer(b.blocked, context={"request": request}).data,
            "created_at": b.created_at,
        } for b in qs]

        paginator = PageNumberPagination()
        page = paginator.paginate_queryset(items, request)
        return paginator.get_paginated_response(page)



# --- 通報作成 ---
class ReportCreateAPI(_Base):
    """POST /api/reports/  {reported_id, reason, comment?, anonymous?}"""
    throttle_scope = "report"
    def post(self, request):
        me = request.user
        data = request.data or {}
        try:
            reported_id = int(data.get("reported_id"))
        except (TypeError, ValueError):
            return Response({"detail":"reported_idが不正です"}, status=400)

        # 理由の妥当性
        valid_reasons = {k for k,_ in getattr(settings, "REPORT_REASONS", [])}
        reason = data.get("reason")
        if not isinstance(reason, str) or reason not in valid_reasons:
            return Response({"detail": f"reasonは{sorted(valid_reasons)}から選択してください"}, status=400)

        reported = get_object_or_404(User._base_manager, id=reported_id, is_active=True)
        if reported.pk == me.pk:
            return Response({"detail": "自分自身は通報できません"}, status=400)
        anonymous = data.get("anonymous") in (True, "true", "1")
        comment = data.get("comment") or ""
        if not isinstance(comment, str) or len(comment) > 2000:
            return Response({"detail": "詳細は2000文字以内で入力してください"}, status=400)

        try:
            with transaction.atomic():
                obj = Report.objects.create(
                    reporter = me,
                    anonymous = anonymous,
                    reported = reported,
                    reason   = reason,
                    comment  = comment.strip()
                )
        except IntegrityError:
            return Response(
                {"detail": "本日は同じ内容で既に通報済みです", "detail_code": "DUPLICATE_REPORT"},
                status=409,
            )
        return Response(ReportSerializer(obj, context={"request": request}).data, status=201)

# --- 自分が出した通報一覧 ---
class ReportsSentAPI(_Base):
    """GET /api/reports/sent/?page=1"""
    def get(self, request):
        me = request.user
        qs = (Report.objects
              .select_related("reporter", "reporter__userprofile", "reported", "reported__userprofile")
              .prefetch_related(
                  "reporter__profile_photos", "reported__profile_photos",
                  "reporter__verifications", "reported__verifications",
              )
              .filter(reporter=me)
              .order_by("-created_at"))
        paginator = PageNumberPagination()
        page = paginator.paginate_queryset(qs, request)
        data = ReportSerializer(page, many=True, context={"request": request}).data
        return paginator.get_paginated_response(data)

# --- 自分が通報された一覧（必要ならUIに表示） ---
class ReportsReceivedAPI(_Base):
    """GET /api/reports/received/?page=1"""
    def get(self, request):
        return Response({"detail": "通報は運営が確認します"}, status=410)


# ---- 可変項目: 定義一覧 ----
class ProfileFieldsAPI(_Base):
    """GET /api/profile-fields/"""
    def get(self, request):
        qs = ProfileField.objects.all().order_by("id")
        data = ProfileFieldSerializer(qs, many=True).data
        return Response({"items": data})

# ---- 可変項目: 自分の値 取得/一括更新 ----
class MeCustomFieldsAPI(_Base):
    """
    GET  /api/me/custom-fields/      -> { values: {<field_key>: <value>, ...} }
    PATCH /api/me/custom-fields/     -> body: {<field_key>: <value>, ...}
    """
    def get(self, request):
        prof = request.user.userprofile
        pfvs = (ProfileFieldValue.objects
                .select_related("field")
                .filter(user_profile=prof))
        values = {pfv.field.field_key: (pfv.value or "") for pfv in pfvs}
        return Response({"values": values})

    def patch(self, request):
        prof = request.user.userprofile
        body = request.data or {}
        if not isinstance(body, dict):
            return Response({"detail": "JSONオブジェクトで送ってください"}, status=400)

        # 既存の定義だけを対象にする
        fields = {f.field_key: f for f in ProfileField.objects.all()}
        updates = {k: (v if v is not None else "") for k,v in body.items() if k in fields}

        if not updates:
            return Response({"detail": "更新対象がありません"}, status=400)

        too_long = [
            fields[key].field_label
            for key, value in updates.items()
            if len(str(value)) > MAX_CUSTOM_FIELD_VALUE_LEN
        ]
        if too_long:
            return Response({
                "detail": f"入力は{MAX_CUSTOM_FIELD_VALUE_LEN}文字以内にしてください",
                "code": "VALUE_TOO_LONG",
            }, status=400)

        missing = [
            fields[key].field_label
            for key, value in updates.items()
            if fields[key].required and not str(value).strip()
        ]
        if missing:
            return Response({
                "detail": f"必須項目が未入力です: {', '.join(missing)}",
                "detail_code": "REQUIRED_FIELDS_MISSING",
                "missing_fields": missing,
            }, status=400)

        # select / radio / checkbox の選択肢バリデーション
        for key, value in updates.items():
            field = fields[key]
            raw_str = str(value).strip()
            if not raw_str:
                continue
            choices = [c.strip() for c in (field.field_choices or "").splitlines() if c.strip()]
            if not choices:
                continue
            allowed = set(choices)
            if field.field_type in ("select", "radio"):
                if raw_str not in allowed:
                    return Response({
                        "detail": f"{field.field_label}の選択肢が不正です",
                        "code": "INVALID_CHOICE",
                    }, status=400)
            elif field.field_type == "checkbox":
                selected = [tok.strip() for tok in raw_str.split(",") if tok.strip()]
                if any(tok not in allowed for tok in selected):
                    return Response({
                        "detail": f"{field.field_label}の選択肢が不正です",
                        "code": "INVALID_CHOICE",
                    }, status=400)

        with transaction.atomic():
            for key, val in updates.items():
                field = fields[key]
                obj, _ = ProfileFieldValue.objects.get_or_create(
                    user_profile=prof, field=field, defaults={"value": str(val)}
                )
                if obj.value != str(val):
                    obj.value = str(val)
                    obj.save(update_fields=["value"])

        # 反映後を返す
        pfvs = (ProfileFieldValue.objects
                .select_related("field")
                .filter(user_profile=prof))
        values = {pfv.field.field_key: (pfv.value or "") for pfv in pfvs}
        return Response({"values": values})



class VerificationsAPI(_Base):
    """GET/POST /api/verifications/"""
    parser_classes = (MultiPartParser, FormParser)
    throttle_scope = "upload"

    def get(self, request):
        me = request.user
        qs = (VerificationSubmission.objects
              .filter(user=me)
              .order_by("-submitted_at"))
        status_q = request.GET.get("status")
        if status_q:
            qs = qs.filter(status=status_q)
        dt_q = request.GET.get("doc_type")
        if dt_q:
            qs = qs.filter(doc_type=dt_q)
        paginator = PageNumberPagination()
        page = paginator.paginate_queryset(qs, request)
        data = VerificationSubmissionSerializer(page, many=True, context={"request": request}).data
        return paginator.get_paginated_response(data)

    def post(self, request):
        me = request.user
        doc_type = (request.data.get("doc_type") or "").strip()
        valid = {c for c,_ in VerificationSubmission.DocType.choices}
        if doc_type not in valid:
            return Response({"detail": f"doc_typeは{sorted(valid)}から選んでください"}, status=400)
        f = request.FILES.get("image")
        if not f:
            return Response({"detail":"imageは必須です"}, status=400)
        err = _validate_image(f)
        if err:
            return err

        try:
            image_bytes = normalize_verification_image(f)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=400)

        with transaction.atomic():
            get_user_model().objects.select_for_update().get(pk=me.pk, is_active=True)
            obj, created = VerificationSubmission.objects.get_or_create(user=me, doc_type=doc_type)
            if not created:
                if obj.status != VerificationSubmission.Status.REJECTED:
                    return Response({"detail": "この種類は既に提出済みです"}, status=400)
                obj.status = VerificationSubmission.Status.PENDING
                obj.reviewer = None
                obj.reviewed_at = None
                obj.submitted_at = timezone.now()
                obj.save(update_fields=["status", "reviewer", "reviewed_at", "submitted_at"])
            VerificationDocument.objects.update_or_create(
                submission=obj, defaults={"image": image_bytes},
            )
        return Response(VerificationSubmissionSerializer(obj).data, status=201)



# 本人確認: 削除（自分の & 未審査のみ）
class VerificationDeleteAPI(_Base):
    """DELETE /api/verifications/<int:pk>/"""
    def delete(self, request, pk):
        me = request.user
        with transaction.atomic():
            obj = get_object_or_404(VerificationSubmission.objects.select_for_update(), user=me, id=pk)
            if obj.status == VerificationSubmission.Status.APPROVED:
                return Response({"detail": "承認済みの書類は取り下げられません"}, status=400)
            if obj.image:
                return Response({"detail": "旧形式の書類の取り下げはお問い合わせください"}, status=409)
            obj.delete()
        return Response({"ok": True})


class MeAvatarAPI(_Base):
    """POST/DELETE /api/me/avatar/  — 後方互換エイリアス（メイン画像を操作）"""
    parser_classes = (MultiPartParser, FormParser)
    throttle_scope = "upload"

    @transaction.atomic
    def post(self, request):
        f = request.FILES.get('image')
        if not f:
            return Response({"detail":"imageは必須です"}, status=400)
        normalized, err = _normalize_public_image(f)
        if err:
            return err
        me = get_object_or_404(User.objects.select_for_update(), pk=request.user.pk, is_active=True)
        # メイン画像(order最小)があれば差し替え、なければ新規追加
        main = ProfilePhoto.objects.filter(user=me).order_by('order', 'created_at').first()
        if main:
            old_storage, old_name = main.image.storage, main.image.name
            main.image = normalized
            main.save(update_fields=["image", "updated_at"])
            if old_name and old_name != main.image.name:
                transaction.on_commit(lambda: old_storage.delete(old_name), robust=True)
        else:
            ProfilePhoto.objects.create(user=me, image=normalized, order=0)
        ProfilePhoto.sync_main_to_profile(me)
        prof = me.userprofile
        prof.refresh_from_db()
        return Response(MeSerializer(prof, context={"request": request}).data, status=201)

    @transaction.atomic
    def delete(self, request):
        me = get_object_or_404(User.objects.select_for_update(), pk=request.user.pk, is_active=True)
        main = ProfilePhoto.objects.filter(user=me).order_by('order', 'created_at').first()
        if main:
            storage, name = main.image.storage, main.image.name
            main.delete()
            ProfilePhoto.compact_order(me)
            ProfilePhoto.sync_main_to_profile(me)
            if name:
                transaction.on_commit(lambda: storage.delete(name), robust=True)
        elif me.userprofile.profile_image:
            profile = me.userprofile
            storage, name = profile.profile_image.storage, profile.profile_image.name
            profile.profile_image = None
            profile.save(update_fields=["profile_image"])
            transaction.on_commit(lambda: storage.delete(name), robust=True)
        return Response({"ok": True})


class MePhotosAPI(_Base):
    """GET/POST /api/me/photos/"""
    parser_classes = (MultiPartParser, FormParser)
    throttle_scope = "upload"

    def get(self, request):
        photos = ProfilePhoto.objects.filter(user=request.user).order_by('order', 'created_at')
        return Response(ProfilePhotoSerializer(photos, many=True, context={"request": request}).data)

    @transaction.atomic
    def post(self, request):
        me = get_object_or_404(User.objects.select_for_update(), pk=request.user.pk, is_active=True)
        if ProfilePhoto.objects.filter(user=me).count() >= MAX_PHOTOS:
            return Response({"detail": f"画像は最大{MAX_PHOTOS}枚です"}, status=400)

        f = request.FILES.get('image')
        if not f:
            return Response({"detail": "imageは必須です"}, status=400)
        normalized, err = _normalize_public_image(f)
        if err:
            return err

        # 末尾に追加
        last = ProfilePhoto.objects.filter(user=me).order_by('-order').first()
        new_order = (last.order + 1) if last else 0

        photo = ProfilePhoto.objects.create(user=me, image=normalized, order=new_order)
        ProfilePhoto.sync_main_to_profile(me)
        return Response(ProfilePhotoSerializer(photo, context={"request": request}).data, status=201)


class MePhotoDeleteAPI(_Base):
    """DELETE /api/me/photos/<id>/"""

    @transaction.atomic
    def delete(self, request, pk):
        me = get_object_or_404(User.objects.select_for_update(), pk=request.user.pk, is_active=True)
        photo = get_object_or_404(ProfilePhoto.objects.filter(user=me), id=pk)
        storage, name = photo.image.storage, photo.image.name
        photo.delete()
        if name:
            transaction.on_commit(lambda: storage.delete(name), robust=True)
        ProfilePhoto.compact_order(me)
        ProfilePhoto.sync_main_to_profile(me)
        return Response({"ok": True})


class MePhotosReorderAPI(_Base):
    """POST /api/me/photos/reorder/  body: {"ordered_ids": [3, 1, 5]}"""

    @transaction.atomic
    def post(self, request):
        me = get_object_or_404(User.objects.select_for_update(), pk=request.user.pk, is_active=True)
        ordered_ids = request.data.get('ordered_ids', [])
        if not isinstance(ordered_ids, list) or any(type(photo_id) is not int for photo_id in ordered_ids):
            return Response({"detail": "ordered_ids は配列で指定してください"}, status=400)

        # 自分の写真IDか検証
        my_ids = set(ProfilePhoto.objects.filter(user=me).values_list('id', flat=True))
        if len(ordered_ids) != len(my_ids) or set(ordered_ids) != my_ids:
            return Response({"detail": "ordered_ids が画像一覧と一致しません"}, status=400)

        ProfilePhoto.reorder(me, ordered_ids)
        ProfilePhoto.sync_main_to_profile(me)
        photos = ProfilePhoto.objects.filter(user=me).order_by('order', 'created_at')
        return Response(ProfilePhotoSerializer(photos, many=True, context={"request": request}).data)


class MeLciqImageAPI(_Base):
    """POST/DELETE /api/me/lciq-image/  (multipart: image)"""
    parser_classes = (MultiPartParser, FormParser)
    throttle_scope = "upload"

    @transaction.atomic
    def post(self, request):
        f = request.FILES.get('image')
        if not f:
            return Response({"detail":"imageは必須です"}, status=400)
        normalized, err = _normalize_public_image(f)
        if err:
            return err
        me = get_object_or_404(User.objects.select_for_update(), pk=request.user.pk, is_active=True)
        prof = me.userprofile
        old_storage = prof.lciq_image.storage if prof.lciq_image else None
        old_name = prof.lciq_image.name if prof.lciq_image else ""
        prof.lciq_image = normalized
        prof.save(update_fields=["lciq_image"])
        if old_storage and old_name and old_name != prof.lciq_image.name:
            transaction.on_commit(lambda s=old_storage, n=old_name: s.delete(n), robust=True)
        return Response(MeSerializer(prof, context={"request": request}).data, status=201)

    @transaction.atomic
    def delete(self, request):
        me = get_object_or_404(User.objects.select_for_update(), pk=request.user.pk, is_active=True)
        prof = me.userprofile
        if prof.lciq_image:
            storage, name = prof.lciq_image.storage, prof.lciq_image.name
            prof.lciq_image = None
            prof.save(update_fields=["lciq_image"])
            if name:
                transaction.on_commit(lambda s=storage, n=name: s.delete(n), robust=True)
        return Response({"ok": True})

# 送信したLike一覧
class LikesSentAPI(_Base):
    """GET /api/likes/sent/?page=1&to_user_id=123"""
    def get(self, request):
        me = request.user
        qs = (Match.objects
              .select_related("to_user", "to_user__userprofile")
              .prefetch_related("to_user__profile_photos", "to_user__verifications")
              .filter(from_user=me, status="like", to_user_id__in=visible_profiles(me).values("user_id"))
              .order_by("-created_at"))
        try:
            tid = _parse_int_param(request.query_params.get("to_user_id"), min_value=1)
        except ValueError:
            return _bad_param("to_user_idが不正です")
        if tid is not None:
            qs = qs.filter(to_user_id=tid)
        paginator = PageNumberPagination()
        page = paginator.paginate_queryset(qs, request)
        data = LikeSentSerializer(page, many=True, context={"request": request}).data
        return paginator.get_paginated_response(data)

# 足跡記録（プロフィール閲覧時に叩く想定）
class FootprintTouchAPI(_Base):
    """POST /api/footprints/<user_id>/touch/"""
    def post(self, request, user_id):
        me = request.user
        other = User._base_manager.filter(id=user_id, is_active=True).first()
        if other is None:
            return Response({"detail": "ユーザーが見つかりません"}, status=404)
        if other.id == me.id:
            return Response({"detail": "自分自身です"}, status=400)
        # ブロック中は非存在と同一の 404 を返す（ブロック検知オラクル対策）
        if conversation_is_blocked(me, other):
            return Response({"detail": "ユーザーが見つかりません"}, status=404)

        # 直近10分以内に同一足跡があれば重複作成しない
        since = timezone.now() - timedelta(minutes=10)
        exists = Footprint.objects.filter(from_user=me, to_user=other, created_at__gt=since).exists()
        if exists:
            return Response({"ok": True, "created": False})  # 200

        fp = Footprint.objects.create(from_user=me, to_user=other)
        return Response({"ok": True, "created": True, "id": fp.id}, status=201)

# アンマッチ / いいね取消（双方向を unmatched に）
class UnmatchAPI(_Base):
    """POST /api/unmatch/<user_id>/"""
    def post(self, request, user_id):
        me = request.user
        other = get_object_or_404(User._base_manager, id=user_id)
        qs = Match.objects.filter(
            Q(from_user=me, to_user=other) | Q(from_user=other, to_user=me)
        )
        if not qs.exists():
            return Response({"ok": False, "changed": 0}, status=404)
        changed = qs.update(status="unmatched")
        return Response({"ok": True, "changed": changed})


class ChatUnreadMapAPI(_Base):
    """
    GET /api/chats/unread-map/
    -> {"count": 3, "by_sender": {"6":2, "9":1}}
    """
    def get(self, request):
        me = request.user
        ct = ContentType.objects.get_for_model(Message)

        unread_mids = Notification.objects.filter(
            user=me, content_type=ct, verb='message', is_read=False
        ).values_list('object_id', flat=True)

        rows = (Message.objects
                .filter(id__in=unread_mids, receiver=me,
                        sender_id__in=visible_profiles(me).values("user_id"))
                .values('sender_id')
                .annotate(cnt=Count('id')))

        by = {str(r['sender_id']): r['cnt'] for r in rows}
        return Response({"count": sum(by.values()), "by_sender": by})


class ChatThreadReadAPI(_Base):
    """
    POST /api/chats/<user_id>/read/
    -> その人からの未読メッセージのみ既読化
    """
    def post(self, request, user_id):
        me = request.user
        ct = ContentType.objects.get_for_model(Message)
        mids = Message.objects.filter(
            sender_id=user_id, receiver_id=me.id,
        ).values_list("id", flat=True)
        changed = Notification.objects.filter(
            user=me, content_type=ct, object_id__in=mids, is_read=False
        ).update(is_read=True)
        return Response({"ok": True, "changed": changed})


class MePreferenceAPI(_Base):
    """GET/PATCH /api/me/preference/ — 廃止済み（410 Gone）"""

    def get(self, request):
        return Response({"detail": "このエンドポイントは廃止されました。"}, status=410)

    def patch(self, request):
        return Response({"detail": "このエンドポイントは廃止されました。"}, status=410)


class RecommendationsAPI(_Base):
    """GET /api/recommendations/ - グローバル採点ルールによるおすすめ一覧（上位50件）"""

    def get(self, request):
        viewer = request.user.userprofile

        # グローバルルールセット取得（無ければ自動作成）
        rules = load_global_rules(create=True)

        # ベースQS（ProfilesAPIと同じブロック除外）
        blk_to = Block.objects.filter(blocker=request.user).values_list("blocked_id", flat=True)
        blk_from = Block.objects.filter(blocked=request.user).values_list("blocker_id", flat=True)
        qs = (UserProfile.objects
              .select_related("user")
              .prefetch_related("user__profile_photos", "user__verifications")
              .exclude(user=request.user)
              .exclude(user_id__in=blk_to)
              .exclude(user_id__in=blk_from)
              .filter(deleted_at__isnull=True)
              .filter(user__is_active=True)
              .annotate(
                  _verification_count=Count(
                      'user__verifications',
                      filter=Q(user__verifications__status='approved'),
                      distinct=True,
                  )
              ))

        # 性指向フォールバック（ProfilesAPIと同等）
        my_sexual_pref = getattr(viewer, "sexual_object_pref", None)
        if my_sexual_pref:
            qs = qs.filter(gender=my_sexual_pref)

        qs = qs.order_by("-id").distinct()

        # N+1 対策 + メモリ上限: 最大 MAX_RECOMMENDATION_CANDIDATES 件に制限し、
        # normal カテゴリの ProfileFieldValue のみまとめて取得（plus 非公開項目の漏洩防止）
        candidates = list(qs[:MAX_RECOMMENDATION_CANDIDATES])
        if candidates:
            pfvs = (ProfileFieldValue.objects
                    .filter(user_profile__in=candidates, field__category="normal")
                    .select_related("field"))
            pfv_map: dict = {}
            for pfv in pfvs:
                pid = pfv.user_profile_id
                if pid not in pfv_map:
                    pfv_map[pid] = {}
                pfv_map[pid][pfv.field.field_key] = pfv.value or ""
            for c in candidates:
                c._cached_custom_values = pfv_map.get(c.pk, {})

        # Python側でスコアリング → eligible のみ残す（ブロック除外済みのため skip_block_check=True）
        results = []
        for candidate in candidates:
            result = score_candidate(viewer, candidate, rules, skip_block_check=True)
            if result["eligible"]:
                results.append((result["score"], result["reasons"], candidate))

        # score 降順で上位50件
        results.sort(key=lambda x: x[0], reverse=True)
        results = results[:50]

        items = []
        for score, reasons, candidate in results:
            profile_data = dict(PublicProfileSerializer(candidate, context={"request": request}).data)
            profile_data["compat_score"] = score
            profile_data["compat_percent"] = compat_percent(score, rules)
            profile_data["compat_reasons"] = reasons
            items.append(profile_data)

        return Response({"items": items})


class MeDeactivateAPI(_Base):
    """POST /api/me/deactivate/ - 退会（ソフトデリート + 個人情報・ストレージ完全削除）"""
    def post(self, request):
        me = request.user
        files_to_delete = []
        with transaction.atomic():
            me = get_user_model().objects.select_for_update().get(pk=me.pk)
            prof = me.userprofile

            # コミット後にストレージ実ファイルを削除する対象を収集
            for photo in ProfilePhoto.objects.filter(user=me):
                if photo.image and photo.image.name:
                    files_to_delete.append((photo.image.storage, photo.image.name))
            if prof.profile_image and prof.profile_image.name:
                files_to_delete.append((prof.profile_image.storage, prof.profile_image.name))
            if prof.lciq_image and prof.lciq_image.name:
                files_to_delete.append((prof.lciq_image.storage, prof.lciq_image.name))
            if prof.id_doc_image and prof.id_doc_image.name:
                id_doc_name = prof.id_doc_image.name
                shared_other = (
                    UserProfile.objects.exclude(pk=prof.pk).filter(id_doc_image=id_doc_name).exists()
                    or VerificationSubmission.objects.exclude(user=me).filter(image=id_doc_name).exists()
                )
                if not shared_other:
                    files_to_delete.append((prof.id_doc_image.storage, id_doc_name))
            for sub in VerificationSubmission.objects.filter(user=me):
                if sub.image and sub.image.name:
                    sub_name = sub.image.name
                    shared_other = (
                        VerificationSubmission.objects.exclude(user=me).filter(image=sub_name).exists()
                        or UserProfile.objects.exclude(pk=prof.pk).filter(id_doc_image=sub_name).exists()
                    )
                    if not shared_other:
                        files_to_delete.append((sub.image.storage, sub_name))

            VerificationDocument.objects.filter(submission__user=me).delete()
            VerificationSubmission.objects.filter(user=me).delete()
            ProfilePhoto.objects.filter(user=me).delete()
            ProfileFieldValue.objects.filter(user_profile=prof).delete()

            # ソフトデリート: 個人情報を完全匿名化
            prof.deleted_at = timezone.now()
            prof.nickname = "退会済みユーザー"
            prof.bio = ""
            prof.date_of_birth = None
            prof.profile_image = None
            prof.lciq_image = None
            prof.id_doc_image = None
            prof.id_doc_verified = False
            prof.main_area = ""
            prof.gender = None
            prof.sexual_object_pref = None
            prof.blood_type = None
            prof.lciq_score = None
            prof.share_plus_profile = False
            prof.latitude = None
            prof.longitude = None
            prof.save(update_fields=[
                "deleted_at", "nickname", "bio", "date_of_birth",
                "profile_image", "lciq_image", "id_doc_image", "id_doc_verified",
                "main_area", "gender", "sexual_object_pref", "blood_type",
                "lciq_score", "share_plus_profile", "latitude", "longitude",
            ])

            EmailAddress.objects.filter(user=me).delete()
            me.is_active = False
            me.username = f"retired-{uuid4().hex}"
            me.email = ""
            me.first_name = ""
            me.last_name = ""
            me.set_unusable_password()
            me.save(update_fields=["is_active", "username", "email", "first_name", "last_name", "password"])

            # トークン失効
            Token.objects.filter(user=me).delete()

            if files_to_delete:
                targets = list(files_to_delete)
                transaction.on_commit(lambda t=targets: _delete_storage_files(t), robust=True)

        return Response({"ok": True, "detail": "退会処理が完了しました"})


class LightRegisterAPI(APIView):
    """
    POST /api/auth/light-register/
    最小5項目（nickname, email, password, gender, sexual_object_pref）で即時登録し、
    DRF Token と /api/me/ 互換ペイロード（unlock 含む）を 201 で返す。
    """
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_scope = "dj_rest_auth_register"

    def post(self, request):
        serializer = LightRegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        email = data["email"]

        try:
            with transaction.atomic():
                # 同時リクエストによる同一メール二重登録を防止
                if connection.vendor == "postgresql":
                    with connection.cursor() as cursor:
                        cursor.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", [email.lower()])

                if (
                    User._base_manager.select_for_update().filter(email__iexact=email).exists()
                    or EmailAddress.objects.select_for_update().filter(email__iexact=email).exists()
                ):
                    return Response(
                        {"email": ["このメールアドレスは既に登録されています。"]},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                username = f"u{uuid4().hex[:12]}"
                while User._base_manager.filter(username=username).exists():
                    username = f"u{uuid4().hex[:12]}"

                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=data["password"],
                    is_active=True,
                )
                EmailAddress.objects.create(
                    user=user,
                    email=email,
                    verified=False,
                    primary=True,
                )
                # core.signals.create_user_profile で自動生成済みの UserProfile を更新
                profile, _ = UserProfile.objects.get_or_create(user=user)
                profile.nickname = data["nickname"]
                profile.gender = data["gender"]
                profile.sexual_object_pref = data["sexual_object_pref"]
                profile.save(update_fields=["nickname", "gender", "sexual_object_pref"])

                token, _ = Token.objects.get_or_create(user=user)
        except IntegrityError:
            return Response(
                {"email": ["このメールアドレスは既に登録されています。"]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        me_data = MeSerializer(profile, context={"request": request}).data
        return Response(
            {"key": token.key, "me": me_data},
            status=status.HTTP_201_CREATED,
        )
