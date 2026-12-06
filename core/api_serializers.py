# core/api_serializers.py
from datetime import date
from allauth.account.models import EmailAddress
from dj_rest_auth.serializers import (
    PasswordChangeSerializer as DjRestPasswordChangeSerializer,
    PasswordResetConfirmSerializer as DjRestPasswordResetConfirmSerializer,
)
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password as django_validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework.authtoken.models import Token
from .models import (
    BLOOD_TYPE_CHOICES, GENDER_CHOICES, SEXUAL_OBJECT_CHOICES,
    UserProfile, ProfilePhoto, Match, Message, Footprint, Report, ProfileField, VerificationSubmission,
)
from .unlock import (
    IDENTIFY_STATUS_NONE,
    build_trust_summary,
    build_unlock_state,
    identify_status_for,
    is_photo_blurred_for_viewer,
    viewer_is_verified,
)
from .utils import geocode_address


def round_coord(value):
    """自宅特定を防ぐため座標を約0.05度（約5km精度）に丸めて保存する。"""
    if value is None:
        return None
    return round(float(value) * 20.0) / 20.0


class TokenRevokingPasswordResetConfirmSerializer(DjRestPasswordResetConfirmSerializer):
    """パスワード再設定確定時に既存の全 DRF Token を失効させる。"""

    def save(self):
        user = super().save()
        Token.objects.filter(user=user).delete()
        return user


class TokenRevokingPasswordChangeSerializer(DjRestPasswordChangeSerializer):
    """パスワード変更時に既存の全 DRF Token を失効させる。"""

    def save(self):
        super().save()
        Token.objects.filter(user=self.user).delete()


User = get_user_model()


class ProfilePhotoSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = ProfilePhoto
        fields = ("id", "image_url", "order")

    def _abs_url(self, url):
        req = self.context.get("request")
        return req.build_absolute_uri(url) if (req and url) else url

    def get_image_url(self, obj):
        if obj.image and getattr(obj.image, "name", ""):
            return self._abs_url(obj.image.url)
        return None


class UserMiniSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "username")


def _prefetched(instance, name):
    """prefetch_related 済みなら一覧（list）を、未取得なら None を返す。"""
    return getattr(instance, "_prefetched_objects_cache", {}).get(name)


def _ordered_photos(user):
    """
    ユーザーの ProfilePhoto を (order, created_at) 順で返す。
    `profile_photos` が prefetch 済みならクエリを発行しない（一覧の N+1 対策）。
    """
    photos = _prefetched(user, "profile_photos")
    if photos is None:
        return list(ProfilePhoto.objects.filter(user=user).order_by("order", "created_at"))
    return sorted(photos, key=lambda p: (p.order, p.created_at))


def _main_photo_url(user, legacy_image, abs_url):
    """ProfilePhoto（正本）の先頭 → 旧 profile_image の順でメイン画像URLを返す。"""
    photos = _ordered_photos(user)
    main = photos[0] if photos else None
    if main and main.image and getattr(main.image, "name", ""):
        return abs_url(main.image.url)
    if legacy_image and getattr(legacy_image, "name", ""):
        return abs_url(legacy_image.url)
    return None


class ProfileSerializer(serializers.ModelSerializer):
    id                  = serializers.SerializerMethodField()   # user.id を返す
    username            = serializers.SerializerMethodField()
    profile_image_url   = serializers.SerializerMethodField()
    photos              = serializers.SerializerMethodField()
    lciq_image_url      = serializers.SerializerMethodField()
    age                 = serializers.SerializerMethodField()
    verification_badge  = serializers.SerializerMethodField()
    verification_count  = serializers.SerializerMethodField()
    is_profile_complete = serializers.SerializerMethodField()   # ★追加
    latitude            = serializers.SerializerMethodField()
    longitude           = serializers.SerializerMethodField()
    # 後方互換: 旧DBカラムではなく正本（identify 承認済み = UserProfile.is_verified）を返す
    id_doc_verified     = serializers.SerializerMethodField()
    trust_tier          = serializers.SerializerMethodField()
    trust_label         = serializers.SerializerMethodField()

    class Meta:
        model  = UserProfile
        fields = (
            "id","username",
            "nickname","bio","main_area","date_of_birth",
            "age","profile_image_url","photos","lciq_image_url",
            "blood_type","gender","sexual_object_pref",
            "plan","plan_expiry","option_expiry","share_plus_profile",
            "lciq_score","id_doc_verified",
            "latitude","longitude",
            "verification_badge","verification_count",
            "trust_tier","trust_label",
            "is_profile_complete",                           # ★追加
        )

    # ------- 既存のユーティリティ（抜粋） -------
    def _abs_url(self, url):
        req = self.context.get("request")
        return req.build_absolute_uri(url) if (req and url) else url

    def get_id(self, obj):
        return obj.user_id

    def get_username(self, obj):
        return getattr(obj.user, "username", None)

    def get_profile_image_url(self, obj):
        # ProfilePhoto が正本。なければ旧 profile_image にフォールバック
        return _main_photo_url(obj.user, getattr(obj, "profile_image", None), self._abs_url)

    def get_photos(self, obj):
        photos = _ordered_photos(obj.user)
        return ProfilePhotoSerializer(photos, many=True, context=self.context).data

    def _identify_status(self, obj):
        cache = self.__dict__.setdefault("_identify_status_cache", {})
        if obj.user_id not in cache:
            cache[obj.user_id] = identify_status_for(obj.user)
        return cache[obj.user_id]

    def get_id_doc_verified(self, obj):
        return self._identify_status(obj) == VerificationSubmission.Status.APPROVED

    def _trust_summary(self, obj):
        cache = self.__dict__.setdefault("_trust_summary_cache", {})
        if obj.user_id not in cache:
            cache[obj.user_id] = build_trust_summary(obj.user, profile=obj)
        return cache[obj.user_id]

    def get_trust_tier(self, obj):
        return self._trust_summary(obj)["trust_tier"]

    def get_trust_label(self, obj):
        return self._trust_summary(obj)["trust_label"]

    def get_lciq_image_url(self, obj):
        f = getattr(obj, "lciq_image", None)
        if f and getattr(f, "name", ""):
            return self._abs_url(f.url)
        return None

    def get_age(self, obj):
        from datetime import date
        if not obj.date_of_birth:
            return None
        d, t = obj.date_of_birth, date.today()
        return t.year - d.year - ((t.month, t.day) < (d.month, d.day))

    def get_latitude(self, obj):
        """住所特定防止のため小数第1位に丸める（約10km精度）"""
        if obj.latitude is None:
            return None
        return round(float(obj.latitude), 1)

    def get_longitude(self, obj):
        if obj.longitude is None:
            return None
        return round(float(obj.longitude), 1)

    def get_verification_badge(self, obj):
        cnt = self.get_verification_count(obj)
        if cnt == 0:
            return None
        return {1: 'blue', 2: 'pink', 3: 'silver'}.get(cnt, 'gold')

    def get_verification_count(self, obj):
        # annotate 済みなら DB アクセスしない
        if hasattr(obj, '_verification_count'):
            return obj._verification_count
        # prefetch 済みなら Python 側で集計（承認済み doc_type の種類数）
        rows = _prefetched(obj.user, "verifications")
        if rows is not None:
            approved = VerificationSubmission.Status.APPROVED
            return len({v.doc_type for v in rows if v.status == approved})
        return obj.verification_count

    # ------- ここが肝：オンボーディング step1 の必須項目で判定 -------
    # 画像/血液型/性別/誕生日/メインエリア/LCIQ は「あとで入力」可
    def get_is_profile_complete(self, obj):
        ok_nickname = bool(obj.nickname and obj.nickname.strip())
        ok_pref     = bool(obj.sexual_object_pref)
        return all([ok_nickname, ok_pref])



class MeSerializer(ProfileSerializer):
    """
    本人専用（/api/me/ 系）。他会員向けの ProfileSerializer には審査状態・unlock を載せない。
    - is_verified    : 身分証明書（identify）が承認済みか（core の権限判定と同一の正本）
    - identify_status: "none" | "pending" | "approved" | "rejected"
    - id_doc_verified: is_verified と同値の後方互換エイリアス（非推奨）
    - unlock         : core/unlock.py の単一の真実（stage / capabilities / next_step 等）
    """
    is_verified     = serializers.SerializerMethodField()
    identify_status = serializers.SerializerMethodField()
    unlock          = serializers.SerializerMethodField()

    class Meta(ProfileSerializer.Meta):
        fields = ProfileSerializer.Meta.fields + ("is_verified", "identify_status", "unlock")

    def get_is_verified(self, obj):
        return self._identify_status(obj) == VerificationSubmission.Status.APPROVED

    def get_identify_status(self, obj):
        return self._identify_status(obj)

    def get_unlock(self, obj):
        return build_unlock_state(
            obj.user, profile=obj, identify_status=self._identify_status(obj),
        )


class LightRegisterSerializer(serializers.Serializer):
    """POST /api/auth/light-register/ 用の最小5項目バリデータ"""
    nickname = serializers.CharField(
        required=True,
        allow_blank=False,
        trim_whitespace=True,
        min_length=1,
        max_length=30,
    )
    email = serializers.EmailField(required=True)
    password = serializers.CharField(required=True, write_only=True, trim_whitespace=False)
    gender = serializers.ChoiceField(required=True, choices=GENDER_CHOICES)
    sexual_object_pref = serializers.ChoiceField(required=True, choices=SEXUAL_OBJECT_CHOICES)

    def validate_email(self, value):
        normalized = value.strip().lower()
        if (
            User._base_manager.filter(email__iexact=normalized).exists()
            or EmailAddress.objects.filter(email__iexact=normalized).exists()
        ):
            raise serializers.ValidationError("このメールアドレスは既に登録されています。")
        return normalized

    def validate(self, attrs):
        candidate = User(
            email=attrs.get("email", ""),
            first_name=attrs.get("nickname", ""),
        )
        try:
            django_validate_password(attrs["password"], user=candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)})
        return attrs


class PublicProfileSerializer(ProfileSerializer):
    has_option = serializers.BooleanField(read_only=True)
    # 閲覧者が未本人確認（かつ本人以外のプロフィール）なら True。段階的解放UIの正本シグナル
    viewer_photo_blurred = serializers.SerializerMethodField()

    class Meta(ProfileSerializer.Meta):
        fields = (
            "id", "nickname", "bio", "main_area", "age", "profile_image_url",
            "photos", "blood_type", "gender", "lciq_score",
            "verification_badge", "verification_count", "has_option",
            "trust_tier", "trust_label",
            "viewer_photo_blurred",
        )

    def get_viewer_photo_blurred(self, obj):
        return is_photo_blurred_for_viewer(
            self.context.get("request"), obj.user_id, target_profile=obj,
        )


class ProfileUpdateSerializer(serializers.ModelSerializer):
    # 空文字を null として受け付ける（必須ではないため）
    date_of_birth      = serializers.DateField(required=False, allow_null=True)
    blood_type         = serializers.ChoiceField(
        choices=BLOOD_TYPE_CHOICES, required=False, allow_null=True, allow_blank=True,
    )
    gender             = serializers.ChoiceField(
        choices=GENDER_CHOICES, required=False, allow_null=True, allow_blank=True,
    )
    sexual_object_pref = serializers.ChoiceField(
        choices=SEXUAL_OBJECT_CHOICES, required=False, allow_null=True, allow_blank=True,
    )
    main_area          = serializers.CharField(required=False, allow_null=True, allow_blank=True, max_length=100)
    bio                = serializers.CharField(required=False, allow_null=True, allow_blank=True, max_length=2000)
    nickname           = serializers.CharField(required=False, allow_null=True, allow_blank=True, max_length=50)
    lciq_score         = serializers.IntegerField(required=False, allow_null=True, min_value=0, max_value=999)
    latitude           = serializers.FloatField(required=False, allow_null=True, min_value=-90.0, max_value=90.0)
    longitude          = serializers.FloatField(required=False, allow_null=True, min_value=-180.0, max_value=180.0)

    class Meta:
        model = UserProfile
        fields = (
            "nickname","bio","main_area","date_of_birth",
            "blood_type","gender","sexual_object_pref",
            "latitude","longitude",
            "lciq_score", "share_plus_profile",
        )

    def validate_date_of_birth(self, value):
        if value is None:
            return None
        today = date.today()
        if value > today:
            raise serializers.ValidationError("生年月日に未来の日付は指定できません。")
        age = today.year - value.year - ((today.month, today.day) < (value.month, value.day))
        if age < 18 or age > 100:
            raise serializers.ValidationError("18歳以上100歳以下の生年月日を入力してください。")
        return value

    def to_internal_value(self, data):
        # 空文字 → None に正規化（DateField等が "" を弾くため）
        if isinstance(data, dict):
            data = {k: (None if v == "" else v) for k, v in data.items()}
        return super().to_internal_value(data)

    def update(self, instance, validated_data):
        old_area = instance.main_area
        if "latitude" in validated_data:
            validated_data["latitude"] = round_coord(validated_data["latitude"])
        if "longitude" in validated_data:
            validated_data["longitude"] = round_coord(validated_data["longitude"])
        res = super().update(instance, validated_data)

        # main_area 変更 & 緯度経度未指定なら自動ジオコード（失敗時は既存座標を壊さない）
        area_changed = "main_area" in validated_data and (validated_data["main_area"] or "") != (old_area or "")
        lat_given    = "latitude" in validated_data
        lon_given    = "longitude" in validated_data
        if area_changed and not (lat_given and lon_given):
            if validated_data["main_area"]:
                lat, lon = geocode_address(validated_data["main_area"])
                if lat is not None and lon is not None:
                    instance.latitude = round_coord(lat)
                    instance.longitude = round_coord(lon)
                    instance.save(update_fields=["latitude", "longitude"])
        return res


class MatchSerializer(serializers.ModelSerializer):
    partner = serializers.SerializerMethodField()

    class Meta:
        model  = Match
        fields = ("id", "status", "created_at", "partner")

    def get_partner(self, obj):
        me = self.context["request"].user
        other = obj.to_user if obj.from_user_id == me.id else obj.from_user
        return PublicProfileSerializer(other.userprofile, context=self.context).data
    



class MessageSerializer(serializers.ModelSerializer):
    is_mine = serializers.SerializerMethodField()

    class Meta:
        model  = Message
        fields = ("id", "text", "is_mine", "created_at", "sender", "receiver")
        extra_kwargs = {
            "text": {"trim_whitespace": False},  # 末尾の全角/半角記号も保持
        }

    def get_is_mine(self, obj):
        req = self.context.get("request")
        return bool(req and getattr(req, "user", None) and obj.sender_id == req.user.id)


class UserBriefSerializer(serializers.ModelSerializer):
    nickname = serializers.SerializerMethodField()
    profile_image_url = serializers.SerializerMethodField()
    main_area = serializers.SerializerMethodField()
    age = serializers.SerializerMethodField()
    lciq_score = serializers.SerializerMethodField()
    trust_tier = serializers.SerializerMethodField()
    trust_label = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id", "nickname", "profile_image_url",
            "main_area", "age", "lciq_score", "trust_tier", "trust_label",
        )

    def _trust_summary(self, obj):
        cache = self.__dict__.setdefault("_trust_summary_cache", {})
        if obj.pk not in cache:
            cache[obj.pk] = build_trust_summary(obj, profile=getattr(obj, "userprofile", None))
        return cache[obj.pk]

    def get_trust_tier(self, obj):
        return self._trust_summary(obj)["trust_tier"]

    def get_trust_label(self, obj):
        return self._trust_summary(obj)["trust_label"]

    def get_nickname(self, obj):
        prof = getattr(obj, "userprofile", None)
        return getattr(prof, "nickname", None)

    def get_profile_image_url(self, obj):
        req = self.context.get("request")
        abs_url = lambda url: req.build_absolute_uri(url) if (req and url) else url
        # ProfilePhoto が正本 → フォールバック: 旧 profile_image
        prof = getattr(obj, "userprofile", None)
        return _main_photo_url(obj, getattr(prof, "profile_image", None), abs_url)

    def get_main_area(self, obj):
        prof = getattr(obj, "userprofile", None)
        return getattr(prof, "main_area", None)

    def get_age(self, obj):
        prof = getattr(obj, "userprofile", None)
        dob = getattr(prof, "date_of_birth", None) if prof else None
        if not dob: return None
        today = date.today()
        return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))

    def get_lciq_score(self, obj):
        prof = getattr(obj, "userprofile", None)
        return getattr(prof, "lciq_score", None)


class LikeReceivedSerializer(serializers.ModelSerializer):
    from_user = PublicProfileSerializer(source="from_user.userprofile", read_only=True)
    class Meta:
        model = Match
        fields = ("id", "from_user", "created_at")



class FootprintSerializer(serializers.ModelSerializer):
    from_user = UserBriefSerializer()

    class Meta:
        model = Footprint
        fields = ("id", "from_user", "created_at")




class ReportSerializer(serializers.ModelSerializer):
    reporter = UserBriefSerializer(read_only=True)
    reported = UserBriefSerializer(read_only=True)

    class Meta:
        model = Report
        fields = ("id", "reporter", "reported", "reason", "comment", "status", "created_at")
        read_only_fields = ("id", "reporter", "status", "created_at")
        

class ProfileFieldSerializer(serializers.ModelSerializer):
    choices = serializers.SerializerMethodField()

    class Meta:
        model = ProfileField
        fields = ("field_key","field_label","field_type","category","required","choices","field_choices")
        read_only_fields = ("field_choices",)

    def get_choices(self, obj):
        if not obj.field_choices:
            return []
        return [s.strip() for s in obj.field_choices.splitlines() if s.strip()]


class VerificationSubmissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = VerificationSubmission
        fields = ("id","doc_type","status","submitted_at","reviewed_at")
        read_only_fields = fields


class LikeSentSerializer(serializers.ModelSerializer):
    to_user = PublicProfileSerializer(source="to_user.userprofile", read_only=True)
    class Meta:
        model = Match
        fields = ("id", "to_user", "created_at")



