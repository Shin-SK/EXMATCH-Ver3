import os
import shutil
import tempfile
from io import BytesIO, StringIO
from datetime import date, timedelta
from unittest.mock import patch
from django.core.management import call_command
from django.core.management.base import CommandError

from PIL import Image
from allauth.account.models import EmailAddress

from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

from core.models import (
    UserProfile, ProfilePhoto, ProfileField, ProfileFieldValue,
    Block, Footprint, Match, Message, Report, VerificationSubmission, VerificationDocument,
    MatchingRuleSet, MatchingRule,
)
from core.compat import score_candidate

User = get_user_model()


class LocalMediaTestCase(TestCase):
    """
    default ストレージをクラス単位の一時ディレクトリ（FileSystemStorage）へ差し替える。
    本番/開発の MediaCloudinaryStorage（api.cloudinary.com）へ一切通信しない自己完結テスト用。
    """

    @classmethod
    def setUpClass(cls):
        media_root = tempfile.mkdtemp(prefix="exmatch-test-media-")
        cls.addClassCleanup(shutil.rmtree, media_root, True)
        storage_override = override_settings(
            MEDIA_ROOT=media_root,
            STORAGES={
                "default": {
                    "BACKEND": "django.core.files.storage.FileSystemStorage",
                    "OPTIONS": {"location": media_root, "base_url": "/media/"},
                },
                "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
            },
        )
        storage_override.enable()
        cls.addClassCleanup(storage_override.disable)
        env_patch = patch.dict(os.environ, {"GOOGLE_MAPS_API_KEY": ""})
        env_patch.start()
        cls.addClassCleanup(env_patch.stop)
        super().setUpClass()


def _make_ruleset():
    """テスト用デフォルトルールセットを返す（なければ作成）"""
    ruleset, _ = MatchingRuleSet.objects.get_or_create(
        name="default", defaults={"is_active": True}
    )
    return ruleset


class GlobalRulesCompatTestCase(TestCase):
    """score_candidate（グローバルルール方式）と /api/recommendations/ の最小テスト"""

    def setUp(self):
        # UserProfile は post_save シグナルで自動作成される
        self.viewer_user = User.objects.create_user(username="viewer", password="pass")
        self.viewer_profile = self.viewer_user.userprofile

        self.cand_user = User.objects.create_user(username="cand1", password="pass")
        self.cand_profile = self.cand_user.userprofile

        self.ruleset = _make_ruleset()

        self.field = ProfileField.objects.create(
            field_key="hobby", field_label="趣味", field_type="select"
        )

    # ------------------------------------------------------------------ #
    # 1) ルールなしでも /api/recommendations/ が 200 で items を返す
    # ------------------------------------------------------------------ #
    def test_recommendations_api_no_rules_returns_200(self):
        client = APIClient()
        client.force_authenticate(user=self.viewer_user)
        response = client.get("/api/recommendations/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("items", response.data)

    # ------------------------------------------------------------------ #
    # 2) mustルール不一致で除外される
    # ------------------------------------------------------------------ #
    def test_must_rule_mismatch_excludes_candidate(self):
        rule = MatchingRule.objects.create(
            ruleset=self.ruleset,
            field=self.field,
            mode="must",
            desired_value="サウナ",
            match_type="eq",
        )
        rules = [rule]
        # cand_profile に hobby の値なし → 除外
        result = score_candidate(self.viewer_profile, self.cand_profile, rules)
        self.assertFalse(result["eligible"])

    # ------------------------------------------------------------------ #
    # 3) bonus一致で加点される
    # ------------------------------------------------------------------ #
    def test_bonus_match_adds_score(self):
        rule = MatchingRule.objects.create(
            ruleset=self.ruleset,
            field=self.field,
            mode="bonus",
            weight=20,
            desired_value="サウナ",
            match_type="eq",
        )
        ProfileFieldValue.objects.create(
            user_profile=self.cand_profile,
            field=self.field,
            value="サウナ",
        )
        rules = [rule]
        result = score_candidate(self.viewer_profile, self.cand_profile, rules)
        self.assertTrue(result["eligible"])
        self.assertEqual(result["score"], 20)
        self.assertEqual(len(result["reasons"]), 1)
        self.assertEqual(result["reasons"][0]["label"], "趣味")

    # ------------------------------------------------------------------ #
    # 4) ブロック双方向で除外される
    # ------------------------------------------------------------------ #
    def test_block_from_viewer_excludes_candidate(self):
        Block.objects.create(blocker=self.viewer_user, blocked=self.cand_user)
        result = score_candidate(self.viewer_profile, self.cand_profile, [])
        self.assertFalse(result["eligible"])

    def test_block_from_candidate_excludes_candidate(self):
        Block.objects.create(blocker=self.cand_user, blocked=self.viewer_user)
        result = score_candidate(self.viewer_profile, self.cand_profile, [])
        self.assertFalse(result["eligible"])

    # ------------------------------------------------------------------ #
    # 5) sexual_object_pref がある場合 gender が一致しないと除外される
    # ------------------------------------------------------------------ #
    def test_sexual_object_pref_excludes_wrong_gender(self):
        self.viewer_profile.sexual_object_pref = "female"
        self.viewer_profile.save()
        self.cand_profile.gender = "male"
        self.cand_profile.save()
        result = score_candidate(self.viewer_profile, self.cand_profile, [])
        self.assertFalse(result["eligible"])

    def test_sexual_object_pref_allows_correct_gender(self):
        self.viewer_profile.sexual_object_pref = "female"
        self.viewer_profile.save()
        self.cand_profile.gender = "female"
        self.cand_profile.save()
        result = score_candidate(self.viewer_profile, self.cand_profile, [])
        self.assertTrue(result["eligible"])

    # ------------------------------------------------------------------ #
    # 6) /api/me/preference/ は 410 を返す（廃止済み）
    # ------------------------------------------------------------------ #
    def test_me_preference_api_returns_410(self):
        client = APIClient()
        client.force_authenticate(user=self.viewer_user)
        for method in ("get", "patch"):
            response = getattr(client, method)("/api/me/preference/")
            self.assertEqual(response.status_code, 410, f"{method} should return 410")


class SecurityTestCase(LocalMediaTestCase):
    """セキュリティ修正の回帰テスト"""

    def setUp(self):
        self.user = User.objects.create_user(username="secuser", password="pass", email="sec@test.com")
        self.user.userprofile.gender = "male"
        self.user.userprofile.sexual_object_pref = "female"
        self.user.userprofile.date_of_birth = date(1990, 1, 1)
        self.user.userprofile.save()
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def verify_sender(self):
        VerificationSubmission.objects.bulk_create([
            VerificationSubmission(
                user=self.user, doc_type=VerificationSubmission.DocType.IDENTIFY,
                status=VerificationSubmission.Status.APPROVED,
                image="tests/placeholder.webp",
            ),
        ])

    def test_message_requires_identity_after_matching(self):
        other = User.objects.create_user(username="matched", password="pass")
        Match.objects.create(from_user=self.user, to_user=other, status="matched")
        response = self.client.get(f"/api/chats/{other.id}/messages/")
        self.assertEqual(response.data["send_denial"], "IDENTITY_REQUIRED")

    def test_public_profile_omits_private_fields(self):
        other = User.objects.create_user(username="public-profile", password="pass")
        response = self.client.get(f"/api/profiles/{other.id}/")
        self.assertEqual(response.status_code, 200)
        self.assertTrue({"date_of_birth", "latitude", "lciq_image_url", "username"}.isdisjoint(response.data))

    # --- ContactAPI レートリミット ---
    @override_settings(
        REST_FRAMEWORK={
            "DEFAULT_AUTHENTICATION_CLASSES": ("rest_framework.authentication.TokenAuthentication",),
            "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
            "DEFAULT_THROTTLE_CLASSES": ["rest_framework.throttling.ScopedRateThrottle"],
            "DEFAULT_THROTTLE_RATES": {"contact": "2/hour"},
        }
    )
    def test_contact_api_throttled(self):
        cache.clear()
        data = {"name": "test", "email": "a@b.com", "subject": "general", "message": "test msg"}
        for _ in range(6):
            resp = self.client.post("/api/contact/", data, format="json")
        self.assertEqual(resp.status_code, 429)

    # --- 10MB超の画像アップロードが拒否される ---
    def test_upload_over_10mb_rejected(self):
        big_file = SimpleUploadedFile("big.jpg", b"\x00" * (10 * 1024 * 1024 + 1), content_type="image/jpeg")
        resp = self.client.post("/api/me/avatar/", {"image": big_file}, format="multipart")
        self.assertEqual(resp.status_code, 400)
        self.assertIn("ファイルサイズ", resp.data.get("detail", ""))

    # --- 非許可MIMEタイプが拒否される ---
    def test_upload_invalid_mime_rejected(self):
        svg_file = SimpleUploadedFile("test.svg", b"<svg></svg>", content_type="image/svg+xml")
        resp = self.client.post("/api/me/avatar/", {"image": svg_file}, format="multipart")
        self.assertEqual(resp.status_code, 400)
        self.assertIn("JPEG", resp.data.get("detail", ""))

    # --- 2000文字超メッセージが拒否される ---
    def test_message_over_2000_chars_rejected(self):
        other = User.objects.create_user(username="other", password="pass")
        Match.objects.create(from_user=self.user, to_user=other, status="matched")
        self.verify_sender()
        long_text = "あ" * 2001
        resp = self.client.post(f"/api/chats/{other.id}/messages/", {"text": long_text}, format="json")
        self.assertEqual(resp.status_code, 400)
        self.assertIn("2000", resp.data.get("detail", ""))

    # --- 非課金ユーザーの送信制限 ---
    def test_free_user_limited_to_one_message(self):
        other = User.objects.create_user(username="other2", password="pass")
        Match.objects.create(from_user=self.user, to_user=other, status="matched")
        self.verify_sender()
        resp1 = self.client.post(f"/api/chats/{other.id}/messages/", {"text": "hello"}, format="json")
        self.assertEqual(resp1.status_code, 201)
        resp2 = self.client.post(f"/api/chats/{other.id}/messages/", {"text": "second"}, format="json")
        self.assertEqual(resp2.status_code, 403)
        self.assertIn("FIRST_MESSAGE_ONLY", resp2.data.get("detail_code", ""))

    # --- staff は送信制限をバイパスできる ---
    def test_staff_bypasses_message_limit(self):
        staff = User.objects.create_user(username="staff", password="pass", is_staff=True)
        other = User.objects.create_user(username="other3", password="pass")
        client = APIClient()
        client.force_authenticate(user=staff)
        for i in range(3):
            resp = client.post(f"/api/chats/{other.id}/messages/", {"text": f"msg{i}"}, format="json")
            self.assertEqual(resp.status_code, 201)

    # --- 緯度経度が丸められて返る ---
    def test_lat_lon_rounded_in_response(self):
        prof = self.user.userprofile
        prof.latitude = 35.6812
        prof.longitude = 139.7671
        prof.save(update_fields=["latitude", "longitude"])
        resp = self.client.get("/api/me/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["latitude"], 35.7)
        self.assertEqual(resp.data["longitude"], 139.8)

    # --- 退会済みユーザーが一覧に出ない ---
    def test_deactivated_user_hidden_from_profiles(self):
        other = User.objects.create_user(username="deleted_user", password="pass")
        other.userprofile.gender = "female"
        other.userprofile.deleted_at = timezone.now()
        other.userprofile.save()
        resp = self.client.get("/api/profiles/")
        self.assertEqual(resp.status_code, 200)
        user_ids = [p["id"] for p in resp.data["results"]]
        self.assertNotIn(other.id, user_ids)


class ProfilePhotoTestCase(LocalMediaTestCase):
    """ProfilePhoto 複数画像 API のテスト"""

    def setUp(self):
        self.user = User.objects.create_user(username="photouser", password="pass")
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def _make_image(self, name="test.jpg", size=100, content_type="image/jpeg"):
        buf = BytesIO()
        Image.new("RGB", (40, 40), "white").save(buf, format="JPEG")
        return SimpleUploadedFile(name, buf.getvalue(), content_type=content_type)

    # --- 画像追加 ---
    def test_add_photo(self):
        resp = self.client.post("/api/me/photos/", {"image": self._make_image()}, format="multipart")
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data["order"], 0)
        self.assertEqual(ProfilePhoto.objects.filter(user=self.user).count(), 1)

    # --- 画像一覧取得 ---
    def test_list_photos(self):
        ProfilePhoto.objects.create(user=self.user, image="profiles/a.jpg", order=0)
        ProfilePhoto.objects.create(user=self.user, image="profiles/b.jpg", order=1)
        resp = self.client.get("/api/me/photos/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.data), 2)
        self.assertEqual(resp.data[0]["order"], 0)
        self.assertEqual(resp.data[1]["order"], 1)

    # --- 5枚上限 ---
    def test_max_5_photos(self):
        for i in range(5):
            ProfilePhoto.objects.create(user=self.user, image=f"profiles/{i}.jpg", order=i)
        resp = self.client.post("/api/me/photos/", {"image": self._make_image()}, format="multipart")
        self.assertEqual(resp.status_code, 400)
        self.assertIn("最大", resp.data["detail"])

    # --- 削除後にorderが詰まる ---
    def test_delete_compacts_order(self):
        p0 = ProfilePhoto.objects.create(user=self.user, image="profiles/a.jpg", order=0)
        p1 = ProfilePhoto.objects.create(user=self.user, image="profiles/b.jpg", order=1)
        p2 = ProfilePhoto.objects.create(user=self.user, image="profiles/c.jpg", order=2)
        self.client.delete(f"/api/me/photos/{p1.id}/")
        remaining = list(ProfilePhoto.objects.filter(user=self.user).order_by("order"))
        self.assertEqual(len(remaining), 2)
        self.assertEqual(remaining[0].order, 0)
        self.assertEqual(remaining[1].order, 1)

    # --- reorder API ---
    def test_reorder(self):
        p0 = ProfilePhoto.objects.create(user=self.user, image="profiles/a.jpg", order=0)
        p1 = ProfilePhoto.objects.create(user=self.user, image="profiles/b.jpg", order=1)
        p2 = ProfilePhoto.objects.create(user=self.user, image="profiles/c.jpg", order=2)
        resp = self.client.post(
            "/api/me/photos/reorder/",
            {"ordered_ids": [p2.id, p0.id, p1.id]},
            format="json",
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data[0]["id"], p2.id)
        self.assertEqual(resp.data[0]["order"], 0)

    # --- reorder: 不正なID ---
    def test_reorder_invalid_ids(self):
        p0 = ProfilePhoto.objects.create(user=self.user, image="profiles/a.jpg", order=0)
        resp = self.client.post(
            "/api/me/photos/reorder/",
            {"ordered_ids": [p0.id, 9999]},
            format="json",
        )
        self.assertEqual(resp.status_code, 400)

    # --- 0枚でもAPIが壊れない ---
    def test_zero_photos_ok(self):
        resp = self.client.get("/api/me/photos/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data, [])

    # --- 詳細APIにphotosが返る ---
    def test_profile_detail_includes_photos(self):
        other = User.objects.create_user(username="other_photo", password="pass")
        other.userprofile.gender = "female"
        other.userprofile.save()
        ProfilePhoto.objects.create(user=other, image="profiles/x.jpg", order=0)
        resp = self.client.get(f"/api/profiles/{other.id}/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("photos", resp.data)
        self.assertEqual(len(resp.data["photos"]), 1)

    # --- avatar API 後方互換 ---
    def test_avatar_api_compat_post(self):
        resp = self.client.post("/api/me/avatar/", {"image": self._make_image()}, format="multipart")
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(ProfilePhoto.objects.filter(user=self.user).count(), 1)

    # --- 一時ローカルストレージに保存され、外部（Cloudinary）へ出ない ---
    def test_uploads_use_local_test_storage(self):
        from django.core.files.storage import FileSystemStorage, default_storage
        resp = self.client.post("/api/me/photos/", {"image": self._make_image()}, format="multipart")
        self.assertEqual(resp.status_code, 201)
        photo = ProfilePhoto.objects.get(user=self.user)
        self.assertIsInstance(photo.image.storage, FileSystemStorage)
        self.assertTrue(default_storage.exists(photo.image.name))
        self.assertIn("/media/profiles/", resp.data["image_url"])

    def test_avatar_api_compat_delete(self):
        ProfilePhoto.objects.create(user=self.user, image="profiles/a.jpg", order=0)
        resp = self.client.delete("/api/me/avatar/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(ProfilePhoto.objects.filter(user=self.user).count(), 0)

    def test_deleting_first_photo_preserves_next_main_photo(self):
        ProfilePhoto.objects.create(user=self.user, image="profiles/a.jpg", order=0)
        next_photo = ProfilePhoto.objects.create(user=self.user, image="profiles/b.jpg", order=1)
        self.assertEqual(self.client.delete("/api/me/avatar/").status_code, 200)
        self.user.userprofile.refresh_from_db()
        self.assertEqual(self.user.userprofile.profile_image.name, next_photo.image.name)

    # --- MIME制限 ---
    def test_invalid_mime_rejected(self):
        svg = SimpleUploadedFile("test.svg", b"<svg></svg>", content_type="image/svg+xml")
        resp = self.client.post("/api/me/photos/", {"image": svg}, format="multipart")
        self.assertEqual(resp.status_code, 400)

    # --- サイズ制限 (10MB超) ---
    def test_oversize_rejected(self):
        big = SimpleUploadedFile("big.jpg", b"\x00" * (10 * 1024 * 1024 + 1), content_type="image/jpeg")
        resp = self.client.post("/api/me/photos/", {"image": big}, format="multipart")
        self.assertEqual(resp.status_code, 400)

    # --- 他人の画像は削除できない ---
    def test_cannot_delete_others_photo(self):
        other = User.objects.create_user(username="other2", password="pass")
        p = ProfilePhoto.objects.create(user=other, image="profiles/x.jpg", order=0)
        resp = self.client.delete(f"/api/me/photos/{p.id}/")
        self.assertEqual(resp.status_code, 404)


class VerificationDocumentTestCase(LocalMediaTestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="document-owner")
        self.api = APIClient()
        self.api.force_authenticate(user=self.user)

    def submit_document(self):
        image = BytesIO()
        Image.new("RGB", (80, 40), "white").save(image, format="PNG")
        upload = SimpleUploadedFile("synthetic.png", image.getvalue(), content_type="image/png")
        return self.api.post("/api/verifications/", {"doc_type": "identify", "image": upload})

    def test_private_document_is_saved_without_public_media_url(self):
        response = self.submit_document()
        self.assertEqual(response.status_code, 201)
        self.assertNotIn("image", response.data)
        document = VerificationDocument.objects.get(submission_id=response.data["id"])
        self.assertFalse(document.submission.image)
        self.assertTrue(bytes(document.image).startswith(b"\xff\xd8"))
        self.assertNotIn("image", self.api.get("/api/verifications/").data["results"][0])

    def test_staff_review_uses_a_private_download(self):
        submission = self.submit_document().data
        url = f"/admin/core/verificationsubmission/{submission['id']}/document/"
        staff = User.objects.create_user(username="ordinary-staff", is_staff=True)
        self.client.force_login(staff)
        self.assertEqual(self.client.get(url).status_code, 403)
        reviewer = User.objects.create_user(username="reviewer", is_staff=True, is_superuser=True)
        self.client.force_login(reviewer)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/jpeg")
        self.assertIn("no-store", response["Cache-Control"])

    def test_rejected_document_can_be_resubmitted_and_withdrawn(self):
        pk = self.submit_document().data["id"]
        VerificationSubmission.objects.filter(pk=pk).update(status="rejected")
        response = self.submit_document()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["id"], pk)
        self.assertEqual(response.data["status"], "pending")
        self.assertEqual(self.api.delete(f"/api/verifications/{pk}/").status_code, 200)
        self.assertFalse(VerificationDocument.objects.filter(submission_id=pk).exists())

    def test_account_deactivation_removes_private_document_and_login_identity(self):
        self.user.email = "document-owner@example.test"
        self.user.save(update_fields=["email"])
        EmailAddress.objects.create(user=self.user, email=self.user.email, verified=True, primary=True)
        pk = self.submit_document().data["id"]
        self.assertEqual(self.api.post("/api/me/deactivate/").status_code, 200)
        self.assertFalse(VerificationDocument.objects.filter(submission_id=pk).exists())
        self.assertFalse(EmailAddress.objects.filter(user=self.user).exists())
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "")
        self.assertFalse(self.user.has_usable_password())
        self.assertTrue(self.user.username.startswith("retired-"))


class MatchVisibilityTestCase(TestCase):
    def test_mutual_likes_have_a_single_visible_match_and_respect_blocks(self):
        first = User.objects.create_user(username="first-like")
        second = User.objects.create_user(username="second-like")
        client = APIClient()
        client.force_authenticate(user=first)
        self.assertFalse(client.post("/api/like/", {"user_id": second.pk}).data["matched"])
        client.force_authenticate(user=second)
        self.assertTrue(client.post("/api/like/", {"user_id": first.pk}).data["matched"])
        self.assertTrue(client.post("/api/like/", {"user_id": first.pk}).data["matched"])
        self.assertEqual(client.get("/api/matches/").data["count"], 1)
        self.assertEqual(Match.objects.count(), 2)
        client.post(f"/api/block/{first.pk}/toggle/")
        self.assertEqual(client.get("/api/matches/").data["count"], 0)
        client.force_authenticate(user=first)
        self.assertEqual(client.get("/api/matches/").data["count"], 0)
        self.assertEqual(client.get(f"/api/profiles/{second.pk}/").status_code, 404)


class LegacyVerificationMigrationTests(TestCase):
    def test_copy_and_purge_legacy_document_are_separate_and_idempotent(self):
        from tempfile import TemporaryDirectory
        from django.core.files.base import ContentFile
        from django.core.files.storage import FileSystemStorage
        owner = User.objects.create_user(username="legacy-document")
        field = VerificationSubmission._meta.get_field("image")
        with TemporaryDirectory() as directory, patch.object(field, "storage", FileSystemStorage(location=directory)):
            submission = VerificationSubmission.objects.create(user=owner, doc_type="identify")
            source = BytesIO()
            Image.new("RGB", (90, 60), "white").save(source, format="PNG")
            submission.image.save("fixture.png", ContentFile(source.getvalue()))
            name = submission.image.name
            output = StringIO()
            call_command("migrate_verification_documents", stdout=output)
            self.assertIn("Legacy submissions: 1", output.getvalue())
            self.assertFalse(VerificationDocument.objects.filter(submission=submission).exists())
            with self.assertRaises(CommandError):
                call_command("migrate_verification_documents", purge=True, stdout=output)
            call_command("migrate_verification_documents", copy=True, stdout=output)
            call_command("migrate_verification_documents", copy=True, stdout=output)
            self.assertTrue(field.storage.exists(name))
            call_command("migrate_verification_documents", purge=True, stdout=output)
            call_command("migrate_verification_documents", purge=True, stdout=output)
            submission.refresh_from_db()
            self.assertFalse(field.storage.exists(name))
            self.assertFalse(submission.image)
            self.assertEqual(VerificationDocument.objects.filter(submission=submission).count(), 1)


    def test_purge_handles_duplicate_identity_references_and_preserves_other_members(self):
        from tempfile import TemporaryDirectory
        from django.core.files.base import ContentFile
        from django.core.files.storage import FileSystemStorage

        owner = User.objects.create_user(username="dual-reference")
        other = User.objects.create_user(username="other-reference")
        field = VerificationSubmission._meta.get_field("image")
        with TemporaryDirectory() as directory:
            storage = FileSystemStorage(location=directory)
            profile_field = UserProfile._meta.get_field("id_doc_image")
            with patch.object(field, "storage", storage), patch.object(profile_field, "storage", storage):
                submission = VerificationSubmission.objects.create(user=owner, doc_type="identify")
                source = BytesIO()
                Image.new("RGB", (90, 60), "white").save(source, format="PNG")
                submission.image.save("dual-reference.png", ContentFile(source.getvalue()))
                name = submission.image.name
                UserProfile.objects.filter(user=owner).update(id_doc_image=name)
                call_command("migrate_verification_documents", copy=True, stdout=StringIO())

                UserProfile.objects.filter(user=other).update(id_doc_image=name)
                with self.assertRaises(CommandError):
                    call_command("migrate_verification_documents", purge=True, stdout=StringIO())
                self.assertTrue(storage.exists(name))

                UserProfile.objects.filter(user=other).update(id_doc_image="")
                call_command("migrate_verification_documents", purge=True, stdout=StringIO())
                submission.refresh_from_db()
                owner.userprofile.refresh_from_db()
                self.assertFalse(submission.image)
                self.assertFalse(owner.userprofile.id_doc_image)
                self.assertFalse(storage.exists(name))


class ReportPrivacyTestCase(TestCase):
    def test_anonymous_reports_are_moderated_and_deduplicated_without_disclosure(self):
        reporter = User.objects.create_user(username="report-source")
        target = User.objects.create_user(username="report-target")
        api = APIClient()
        api.force_authenticate(user=reporter)
        payload = {"reported_id": target.pk, "reason": "abuse", "comment": "Review fixture", "anonymous": True}
        self.assertEqual(api.post("/api/reports/", payload, format="json").status_code, 201)
        self.assertEqual(api.post("/api/reports/", payload, format="json").status_code, 409)
        report = Report.objects.get(reported=target)
        self.assertTrue(report.anonymous)
        self.assertEqual(report.reporter, reporter)
        api.force_authenticate(user=target)
        self.assertEqual(api.get("/api/reports/received/").status_code, 410)
        target.refresh_from_db()
        self.assertTrue(target.is_active)

class SignupFlowTestCase(TestCase):
    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
        FRONTEND_BASE_URL="http://localhost:5189",
    )
    def test_signup_email_verification_unlocks_profile_browsing(self):
        from django.core import mail
        from allauth.account.models import EmailConfirmationHMAC

        api = APIClient()
        credentials = {
            "username": "new-preview-user",
            "email": "new-preview-user@example.test",
            "password1": "EXMatch-Synthetic-2026!",
            "password2": "EXMatch-Synthetic-2026!",
        }
        response = api.post("/api/auth/registration/", credentials, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(len(mail.outbox), 1)
        address = EmailAddress.objects.get(email=credentials["email"])
        self.assertFalse(address.verified)

        key = EmailConfirmationHMAC(address).key
        response = api.get(f"/api/auth/registration/account-confirm-email/{key}/")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "http://localhost:5189/login?verified=1&next=/search")
        address.refresh_from_db()
        self.assertTrue(address.verified)

        response = api.post("/api/auth/login/", {
            "username": credentials["username"], "password": credentials["password1"],
        }, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        api.credentials(HTTP_AUTHORIZATION="Token " + response.data["key"])
        self.assertEqual(api.get("/api/profiles/").status_code, 200)


class PlusProfileVisibilityTestCase(TestCase):
    def test_requires_consent_identity_match_and_active_option(self):
        viewer = User.objects.create_user(username="plus-viewer")
        target = User.objects.create_user(username="plus-target")
        field = ProfileField.objects.create(field_key="plus-fixture", field_label="サンプル", field_type="text", category="plus")
        ProfileFieldValue.objects.create(user_profile=target.userprofile, field=field, value="private example")
        api = APIClient()
        api.force_authenticate(user=viewer)
        url = f"/api/profiles/{target.pk}/"

        # 有料期限だけ、本人確認後、同意後の順に条件を加える。
        viewer.userprofile.option_expiry = timezone.now() + timedelta(days=10)
        viewer.userprofile.save(update_fields=["option_expiry"])
        self.assertNotIn("plus_profile", api.get(url).data)
        VerificationSubmission.objects.bulk_create([
            VerificationSubmission(user=member, doc_type="identify", status="approved")
            for member in (viewer, target)
        ])
        Match.objects.create(from_user=viewer, to_user=target, status="matched")
        self.assertNotIn("plus_profile", api.get(url).data)
        target.userprofile.share_plus_profile = True
        target.userprofile.save(update_fields=["share_plus_profile"])
        self.assertEqual(api.get(url).data["plus_profile"], [{"label": "サンプル", "value": "private example"}])
        viewer.userprofile.option_expiry = timezone.now() - timedelta(days=1)
        viewer.userprofile.save(update_fields=["option_expiry"])
        self.assertNotIn("plus_profile", api.get(url).data)

class MessageHistoryTestCase(TestCase):
    def test_latest_page_and_older_cursor_do_not_overlap(self):
        viewer = User.objects.create_user(username="history-viewer")
        partner = User.objects.create_user(username="history-partner")
        rows = Message.objects.bulk_create([
            Message(sender=partner, receiver=viewer, text=f"message {n}")
            for n in range(105)
        ])
        client = APIClient()
        client.force_authenticate(user=viewer)
        url = f"/api/chats/{partner.pk}/messages/"
        latest = client.get(url).data
        self.assertTrue(latest["has_older"])
        self.assertEqual([item["id"] for item in latest["items"]], [row.pk for row in rows[-50:]])
        older = client.get(url, {"before": latest["items"][0]["id"]}).data
        self.assertEqual([item["id"] for item in older["items"]], [row.pk for row in rows[5:55]])
        earliest = client.get(url, {"before": older["items"][0]["id"]}).data
        self.assertFalse(earliest["has_older"])
        self.assertEqual(len(earliest["items"]), 5)
        new = Message.objects.bulk_create([Message(sender=partner, receiver=viewer, text="new")])[0]
        self.assertEqual(client.get(url, {"after": rows[-1].pk}).data["items"][0]["id"], new.pk)

class PasswordRecoveryTestCase(TestCase):
    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
        FRONTEND_BASE_URL="http://localhost:5189",
    )
    def test_email_link_completes_recovery_and_old_password_stops_working(self):
        import re
        from urllib.parse import parse_qs, urlsplit
        from django.core import mail

        user = User.objects.create_user(
            username="reset-preview", email="reset-preview@example.test",
            password="Original-Synthetic-2026!",
        )
        EmailAddress.objects.create(user=user, email=user.email, primary=True, verified=True)
        client = APIClient()
        reset = client.post("/api/auth/password/reset/", {"email": user.email}, format="json")
        self.assertEqual(reset.status_code, 200, reset.data)
        self.assertEqual(len(mail.outbox), 1)
        link = re.search(r"https?://[^\s]+/password/reset/[^\s]+", mail.outbox[0].body)
        self.assertIsNotNone(link)
        redirect = client.get(urlsplit(link.group()).path)
        self.assertEqual(redirect.status_code, 302)
        url = urlsplit(redirect["Location"])
        self.assertEqual(url.path, "/password/reset")
        values = parse_qs(url.fragment)
        new_password = "Updated-Synthetic-2026!"
        confirm = client.post("/api/auth/password/reset/confirm/", {
            "uid": values["uid"][0], "token": values["token"][0],
            "new_password1": new_password, "new_password2": new_password,
        }, format="json")
        self.assertEqual(confirm.status_code, 200, confirm.data)
        user.refresh_from_db()
        self.assertTrue(user.check_password(new_password))
        self.assertFalse(user.check_password("Original-Synthetic-2026!"))

class OperationsReviewTestCase(TestCase):
    def setUp(self):
        self.reviewer = User.objects.create_superuser(username="ops-reviewer", password="Synthetic!")
        self.member = User.objects.create_user(username="ops-member")
        self.client.force_login(self.reviewer)

    def test_report_review_records_reviewer_and_keeps_original_evidence(self):
        report = Report.objects.create(
            reporter=self.reviewer, reported=self.member, reason="abuse", comment="原文",
        )
        response = self.client.post(f"/admin/core/report/{report.pk}/change/", {
            "status": "ACTION_TAKEN", "review_note": "運営確認済み", "comment": "上書きしない", "_save": "1",
        })
        self.assertEqual(response.status_code, 302)
        report.refresh_from_db()
        self.assertEqual(report.reviewed_by, self.reviewer)
        self.assertIsNotNone(report.reviewed_at)
        self.assertEqual(report.review_note, "運営確認済み")
        self.assertEqual(report.comment, "原文")

    def test_document_review_records_and_clears_reviewer_on_reopen(self):
        submission = VerificationSubmission.objects.create(user=self.member, doc_type="identify")
        url = f"/admin/core/verificationsubmission/{submission.pk}/change/"
        for state in ("approved", "pending"):
            response = self.client.post(url, {"status": state, "_save": "1"})
            self.assertEqual(response.status_code, 302)
            submission.refresh_from_db()
            self.assertEqual(submission.status, state)
            self.assertEqual(submission.reviewer, self.reviewer if state == "approved" else None)


class ContactDeliveryTestCase(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.payload = {
            "name": "画面確認",
            "email": "review@example.test",
            "subject": "bug",
            "message": "テスト問い合わせ",
        }

    @patch("core.api_contact.EmailMessage.send", side_effect=[1, OSError("mail error")])
    def test_receipt_failure_does_not_reject_accepted_contact(self, send):
        response = self.client.post("/api/contact/", self.payload, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, {"ok": True, "receipt_sent": False})
        self.assertEqual(send.call_count, 2)

    @patch("core.api_contact.EmailMessage.send", return_value=0)
    def test_unaccepted_contact_does_not_send_receipt(self, send):
        response = self.client.post("/api/contact/", self.payload, format="json")
        self.assertEqual(response.status_code, 503)
        send.assert_called_once()

    @override_settings(EMAIL_BACKEND="post_office.EmailBackend")
    def test_queue_accepts_both_messages_without_claiming_delivery(self):
        from post_office.models import Email

        response = self.client.post("/api/contact/", self.payload, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, {"ok": True, "receipt_sent": False})
        self.assertEqual(Email.objects.count(), 2)


class LegacyModerationTestCase(TestCase):
    def setUp(self):
        self.member = User.objects.create_user(username="legacy-moderator")
        self.target = User.objects.create_user(username="legacy-target")
        self.client.force_login(self.member)

    def test_block_requires_a_post_and_shares_api_state(self):
        url = f"/block/{self.target.pk}/"
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertFalse(Block.objects.filter(blocker=self.member).exists())
        self.assertTrue(self.client.post(url).json()["blocked"])
        api_client = APIClient()
        api_client.force_authenticate(self.member)
        response = api_client.post(f"/api/block/{self.target.pk}/toggle/")
        self.assertFalse(response.json()["blocked"])

    def test_report_rejects_missing_and_invalid_input(self):
        url = "/reports/create/"
        self.assertEqual(self.client.post(url).status_code, 400)
        self.assertEqual(self.client.post(url, {"user_id": self.member.pk, "reason": "abuse"}).status_code, 400)
        self.assertEqual(self.client.post(url, {"user_id": self.target.pk, "reason": "unknown"}).status_code, 400)
        self.assertFalse(Report.objects.exists())


# ====================================================================== #
# Phase A: 本人確認状態の正規化 / 相性・段階解放メタデータ / N+1 回帰テスト
# ====================================================================== #
def _approve_identity(user, status=VerificationSubmission.Status.APPROVED, doc_type="identify"):
    submission, _ = VerificationSubmission.objects.update_or_create(
        user=user, doc_type=doc_type, defaults={"status": status},
    )
    return submission


class VerificationStatusAPITestCase(LocalMediaTestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="status-member")
        self.api = APIClient()
        self.api.force_authenticate(user=self.user)

    def me(self):
        response = self.api.get("/api/me/")
        self.assertEqual(response.status_code, 200)
        return response.data

    def test_me_reports_identify_status_lifecycle(self):
        data = self.me()
        self.assertIs(data["is_verified"], False)
        self.assertEqual(data["identify_status"], "none")
        self.assertIs(data["id_doc_verified"], False)

        for state, verified in (("pending", False), ("rejected", False), ("approved", True)):
            _approve_identity(self.user, status=state)
            data = self.me()
            self.assertEqual(data["identify_status"], state)
            self.assertIs(data["is_verified"], verified)
            # 後方互換フィールドは正本と常に一致する
            self.assertIs(data["id_doc_verified"], verified)
            self.assertEqual(data["is_verified"], self.user.userprofile.is_verified)

    def test_other_documents_and_legacy_flag_do_not_mark_identity_verified(self):
        _approve_identity(self.user, doc_type="income")
        UserProfile.objects.filter(user=self.user).update(id_doc_verified=True)
        data = self.me()
        self.assertIs(data["is_verified"], False)
        self.assertEqual(data["identify_status"], "none")
        self.assertIs(data["id_doc_verified"], False)
        self.assertEqual(data["verification_count"], 1)

    def test_me_patch_returns_verification_fields(self):
        _approve_identity(self.user)
        response = self.api.patch("/api/me/", {"nickname": "更新後"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["nickname"], "更新後")
        self.assertIs(response.data["is_verified"], True)
        self.assertEqual(response.data["identify_status"], "approved")

    def test_partner_payloads_do_not_expose_review_state(self):
        partner = User.objects.create_user(username="status-partner")
        _approve_identity(partner, status="rejected")
        Match.objects.create(from_user=self.user, to_user=partner, status="matched")
        response = self.api.get("/api/matches/")
        self.assertEqual(response.status_code, 200)
        payload = response.data["results"][0]["partner"]
        self.assertNotIn("identify_status", payload)
        self.assertNotIn("is_verified", payload)
        self.assertIs(payload["id_doc_verified"], False)

    def test_verified_filter_uses_identify_approval_only(self):
        legacy = User.objects.create_user(username="legacy-flag-only")
        approved = User.objects.create_user(username="identify-approved")
        UserProfile.objects.filter(user=legacy).update(id_doc_verified=True)
        _approve_identity(approved)
        response = self.api.get("/api/profiles/", {"verified": "1"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual([row["id"] for row in response.data["results"]], [approved.pk])


class ProfileDetailCompatTestCase(LocalMediaTestCase):
    def setUp(self):
        self.viewer = User.objects.create_user(username="compat-viewer")
        self.target = User.objects.create_user(username="compat-target")
        self.api = APIClient()
        self.api.force_authenticate(user=self.viewer)
        self.url = f"/api/profiles/{self.target.pk}/"

    def add_rule(self, key, label, weight, mode="bonus", desired="yes", target_value=None):
        field = ProfileField.objects.create(field_key=key, field_label=label, field_type="text")
        MatchingRule.objects.create(
            ruleset=_make_ruleset(), field=field, mode=mode, weight=weight,
            desired_value=desired, match_type="eq",
        )
        if target_value is not None:
            ProfileFieldValue.objects.create(
                user_profile=self.target.userprofile, field=field, value=target_value,
            )

    def test_compat_score_is_percentage_with_reason_labels(self):
        self.add_rule("sauna", "サウナ", 30, target_value="yes")
        self.add_rule("camp", "キャンプ", 10, target_value="no")
        self.add_rule("cafe", "カフェ", 20, target_value="yes")
        data = self.api.get(self.url).data
        self.assertEqual(data["compat_score"], 83)  # (30 + 20) / 60
        self.assertEqual(data["compat_reasons"], ["サウナ", "カフェ"])

    def test_compat_reasons_are_capped_at_three(self):
        for n in range(5):
            self.add_rule(f"fixture-{n}", f"項目{n}", 10 + n, target_value="yes")
        data = self.api.get(self.url).data
        self.assertEqual(data["compat_score"], 100)
        self.assertEqual(data["compat_reasons"], ["項目4", "項目3", "項目2"])

    def test_compat_is_null_without_rules_and_does_not_write_on_get(self):
        data = self.api.get(self.url).data
        self.assertIsNone(data["compat_score"])
        self.assertEqual(data["compat_reasons"], [])
        self.assertFalse(MatchingRuleSet.objects.exists())

    def test_compat_is_null_when_must_rule_fails(self):
        self.add_rule("must-fixture", "必須", 10, mode="must", target_value="no")
        self.add_rule("bonus-fixture", "加点", 10, target_value="yes")
        data = self.api.get(self.url).data
        self.assertIsNone(data["compat_score"])
        self.assertEqual(data["compat_reasons"], [])

    def test_viewer_photo_blurred_follows_viewer_identity(self):
        ProfilePhoto.objects.create(user=self.target, image="profiles/compat.jpg", order=0)
        data = self.api.get(self.url).data
        self.assertIs(data["viewer_photo_blurred"], True)
        # 既存キーは維持される
        for key in ("id", "nickname", "photos", "profile_image_url", "lciq_score",
                    "verification_badge", "verification_count", "has_option"):
            self.assertIn(key, data)
        self.assertEqual(len(data["photos"]), 1)

        _approve_identity(self.viewer)
        self.assertIs(self.api.get(self.url).data["viewer_photo_blurred"], False)

    def test_own_profile_is_never_blurred_and_has_no_compat(self):
        self.add_rule("self-fixture", "自分", 10, target_value="yes")
        data = self.api.get(f"/api/profiles/{self.viewer.pk}/").data
        self.assertIs(data["viewer_photo_blurred"], False)
        self.assertIsNone(data["compat_score"])
        self.assertEqual(data["compat_reasons"], [])

    def test_list_carries_viewer_photo_blurred(self):
        rows = self.api.get("/api/profiles/").data["results"]
        self.assertEqual([row["viewer_photo_blurred"] for row in rows], [True])
        _approve_identity(self.viewer)
        rows = self.api.get("/api/profiles/").data["results"]
        self.assertEqual([row["viewer_photo_blurred"] for row in rows], [False])

    def test_recommendations_includes_compat_percent_alongside_raw_score(self):
        # 合計ウェイト 150 (>100) でも compat_percent は 0-100 に正規化され、compat_score は生点数を維持
        self.add_rule("rec-a", "アウトドア", 90, target_value="yes")
        self.add_rule("rec-b", "旅行", 60, target_value="no")
        items = self.api.get("/api/recommendations/").data["items"]
        target_row = next(row for row in items if row["id"] == self.target.pk)
        self.assertEqual(target_row["compat_score"], 90)
        self.assertEqual(target_row["compat_percent"], 60)

    def test_inactive_ruleset_disables_compat_scoring(self):
        self.add_rule("inactive-a", "音楽", 40, target_value="yes")
        MatchingRuleSet.objects.filter(name="default").update(is_active=False)

        detail = self.api.get(self.url).data
        self.assertIsNone(detail["compat_score"])
        self.assertEqual(detail["compat_reasons"], [])

        items = self.api.get("/api/recommendations/").data["items"]
        target_row = next(row for row in items if row["id"] == self.target.pk)
        self.assertEqual(target_row["compat_score"], 0)
        self.assertIsNone(target_row["compat_percent"])
        self.assertEqual(target_row["compat_reasons"], [])


class ProfileListQueryCountTestCase(LocalMediaTestCase):
    """一覧系APIのクエリ数が件数に比例しない（N+1 が無い）ことを保証する。"""

    def setUp(self):
        self.viewer = User.objects.create_user(username="query-viewer")
        self.api = APIClient()
        self.api.force_authenticate(user=self.viewer)
        self.seq = 0

    def add_members(self, count, matched=False, chatted=False, blocked=False):
        for _ in range(count):
            self.seq += 1
            member = User.objects.create_user(username=f"query-member-{self.seq}")
            for order in range(2):
                ProfilePhoto.objects.create(
                    user=member, image=f"profiles/q{self.seq}-{order}.jpg", order=order,
                )
            _approve_identity(member)
            if matched:
                Match.objects.create(from_user=self.viewer, to_user=member, status="matched")
            if chatted:
                Message.objects.create(sender=member, receiver=self.viewer, text=f"hi {self.seq}")
            if blocked:
                Block.objects.create(blocker=self.viewer, blocked=member)

    def count_queries(self, url):
        self.api.get(url)  # warm-up（ContentType 等のキャッシュを除外）
        with CaptureQueriesContext(connection) as ctx:
            response = self.api.get(url)
        self.assertEqual(response.status_code, 200)
        return len(ctx.captured_queries), response

    def test_profiles_list_query_count_is_constant(self):
        self.add_members(2)
        small, _ = self.count_queries("/api/profiles/")
        self.add_members(8)
        large, response = self.count_queries("/api/profiles/")
        self.assertEqual(len(response.data["results"]), 10)
        self.assertTrue(all(len(row["photos"]) == 2 for row in response.data["results"]))
        self.assertTrue(all(row["profile_image_url"].endswith("-0.jpg") for row in response.data["results"]))
        self.assertEqual(small, large)
        self.assertLessEqual(large, 9)

    def test_matches_list_query_count_is_constant(self):
        self.add_members(2, matched=True)
        small, _ = self.count_queries("/api/matches/")
        self.add_members(6, matched=True)
        large, response = self.count_queries("/api/matches/")
        self.assertEqual(response.data["count"], 8)
        self.assertTrue(all(row["partner"]["id_doc_verified"] for row in response.data["results"]))
        self.assertEqual(small, large)

    def test_chat_threads_query_count_is_constant(self):
        self.add_members(2, chatted=True)
        small, _ = self.count_queries("/api/chats/")
        self.add_members(6, chatted=True)
        large, response = self.count_queries("/api/chats/")
        self.assertEqual(response.data["count"], 8)
        self.assertTrue(all(row["partner"]["profile_image_url"].endswith("-0.jpg") for row in response.data["results"]))
        self.assertEqual(small, large)

    def test_blocks_list_query_count_is_constant(self):
        self.add_members(2, blocked=True)
        small, _ = self.count_queries("/api/blocks/")
        self.add_members(6, blocked=True)
        large, response = self.count_queries("/api/blocks/")
        self.assertEqual(response.data["count"], 8)
        self.assertTrue(all(row["user"]["profile_image_url"].endswith("-0.jpg") for row in response.data["results"]))
        self.assertEqual(small, large)


# ====================================================================== #
# ライト登録（POST /api/auth/light-register/）＆段階的アンロック（me.unlock）
# ====================================================================== #
class LightRegisterTestCase(LocalMediaTestCase):
    def setUp(self):
        cache.clear()
        self.candidate = User.objects.create_user(username="light-candidate", password="Synthetic-Password-2026!")
        self.candidate.userprofile.nickname = "候補さん"
        self.candidate.userprofile.gender = "female"
        self.candidate.userprofile.sexual_object_pref = "male"
        self.candidate.userprofile.save()

    def _payload(self, **overrides):
        base = {
            "nickname": "ライト太郎",
            "email": "Light.Taro@Example.Test",
            "password": "EXMatch-Synthetic-2026!",
            "gender": "male",
            "sexual_object_pref": "female",
        }
        base.update(overrides)
        return base

    def test_light_register_returns_token_and_unlocks_immediate_browsing_and_like(self):
        api = APIClient()
        res = api.post("/api/auth/light-register/", self._payload(), format="json")
        self.assertEqual(res.status_code, 201, res.data)
        self.assertTrue(res.data["key"])

        me = res.data["me"]
        self.assertEqual(me["nickname"], "ライト太郎")
        self.assertEqual(me["gender"], "male")
        self.assertEqual(me["sexual_object_pref"], "female")
        self.assertIs(me["is_verified"], False)
        self.assertEqual(me["identify_status"], "none")

        unlock = me["unlock"]
        self.assertEqual(unlock["stage"], 0)
        self.assertIs(unlock["basic_profile_complete"], False)
        self.assertEqual(unlock["missing_basic_fields"], ["date_of_birth", "main_area", "bio"])
        self.assertEqual(
            unlock["capabilities"],
            {
                "can_browse": True,
                "can_like": True,
                "can_message": False,
                "can_view_clear_photos": False,
                "can_view_plus_profile": False,
            },
        )
        self.assertEqual(unlock["next_step"]["key"], "basic_profile")
        self.assertEqual(unlock["next_step"]["cta_to"], "/profile/edit")

        addr = EmailAddress.objects.get(email="light.taro@example.test")
        self.assertFalse(addr.verified)
        self.assertTrue(addr.primary)

        # 返却された Token で即座に /api/me/, /api/profiles/, /api/recommendations/, /api/like/ が通る
        authed = APIClient()
        authed.credentials(HTTP_AUTHORIZATION="Token " + res.data["key"])

        me_resp = authed.get("/api/me/")
        self.assertEqual(me_resp.status_code, 200)
        self.assertEqual(me_resp.data["unlock"]["stage"], 0)

        profiles_resp = authed.get("/api/profiles/")
        self.assertEqual(profiles_resp.status_code, 200)
        cand_rows = [r for r in profiles_resp.data["results"] if r["id"] == self.candidate.pk]
        self.assertEqual(len(cand_rows), 1)
        self.assertIs(cand_rows[0]["viewer_photo_blurred"], True)

        rec_resp = authed.get("/api/recommendations/")
        self.assertEqual(rec_resp.status_code, 200)
        self.assertIn("items", rec_resp.data)

        like_resp = authed.post("/api/like/", {"user_id": self.candidate.pk}, format="json")
        self.assertEqual(like_resp.status_code, 200)
        self.assertIs(like_resp.data["ok"], True)

        # マッチ成立後も未本人確認のためメッセージ送信は IDENTITY_REQUIRED で 403
        Match.objects.filter(from_user_id=me["id"], to_user=self.candidate).update(status="matched")
        msg_resp = authed.post(
            f"/api/chats/{self.candidate.pk}/messages/", {"text": "こんにちは"}, format="json",
        )
        self.assertEqual(msg_resp.status_code, 403)
        self.assertEqual(msg_resp.data["detail_code"], "IDENTITY_REQUIRED")

    def test_light_register_rejects_duplicate_email_case_insensitively(self):
        api = APIClient()
        first = api.post("/api/auth/light-register/", self._payload(), format="json")
        self.assertEqual(first.status_code, 201)
        dup = api.post(
            "/api/auth/light-register/",
            self._payload(email="LIGHT.TARO@EXAMPLE.TEST"),
            format="json",
        )
        self.assertEqual(dup.status_code, 400)
        self.assertIn("email", dup.data)

    def test_light_register_rejects_weak_password(self):
        api = APIClient()
        res = api.post("/api/auth/light-register/", self._payload(password="12345678"), format="json")
        self.assertEqual(res.status_code, 400)
        self.assertIn("password", res.data)

    def test_light_register_rejects_missing_and_invalid_fields(self):
        api = APIClient()
        missing = api.post("/api/auth/light-register/", {}, format="json")
        self.assertEqual(missing.status_code, 400)
        for field in ("nickname", "email", "password", "gender", "sexual_object_pref"):
            self.assertIn(field, missing.data)

        bad = api.post(
            "/api/auth/light-register/",
            self._payload(nickname="あ" * 31, gender="other", sexual_object_pref="other"),
            format="json",
        )
        self.assertEqual(bad.status_code, 400)
        self.assertIn("nickname", bad.data)
        self.assertIn("gender", bad.data)
        self.assertIn("sexual_object_pref", bad.data)

    def test_light_register_ignores_stale_authorization_header(self):
        api = APIClient()
        api.credentials(HTTP_AUTHORIZATION="Token stale-invalid-token")
        res = api.post(
            "/api/auth/light-register/",
            self._payload(email="stale-header@example.test"),
            format="json",
        )
        self.assertEqual(res.status_code, 201)


class UnlockLifecycleTestCase(LocalMediaTestCase):
    def setUp(self):
        self.viewer = User.objects.create_user(username="unlock-viewer")
        self.viewer.userprofile.nickname = "進行太郎"
        self.viewer.userprofile.gender = "male"
        self.viewer.userprofile.sexual_object_pref = "female"
        self.viewer.userprofile.save()

        self.target = User.objects.create_user(username="unlock-target")
        self.target.userprofile.gender = "female"
        self.target.userprofile.save()

        self.api = APIClient()
        self.api.force_authenticate(user=self.viewer)

    def test_unlock_stage_progression_lv0_to_lv2(self):
        # Lv0: 基本プロフ未完了
        me = self.api.get("/api/me/").data
        self.assertEqual(me["unlock"]["stage"], 0)
        self.assertIs(me["unlock"]["basic_profile_complete"], False)
        self.assertEqual(me["unlock"]["missing_basic_fields"], ["date_of_birth", "main_area", "bio"])
        self.assertEqual(me["unlock"]["next_step"]["key"], "basic_profile")
        self.assertIs(self.api.get(f"/api/profiles/{self.target.pk}/").data["viewer_photo_blurred"], True)

        # Lv1: 基本プロフ完了（date_of_birth, main_area, bio を入力）
        patched = self.api.patch(
            "/api/me/",
            {"date_of_birth": "1993-05-12", "main_area": "東京都 渋谷区", "bio": "よろしくお願いします。"},
            format="json",
        ).data
        self.assertEqual(patched["unlock"]["stage"], 1)
        self.assertIs(patched["unlock"]["basic_profile_complete"], True)
        self.assertEqual(patched["unlock"]["missing_basic_fields"], [])
        self.assertEqual(patched["unlock"]["identify_status"], "none")
        self.assertEqual(patched["unlock"]["next_step"]["key"], "identify")
        self.assertEqual(patched["unlock"]["next_step"]["cta_to"], "/profile/edit#verification")
        self.assertIs(self.api.get(f"/api/profiles/{self.target.pk}/").data["viewer_photo_blurred"], True)

        # 本人確認提出（pending）
        _approve_identity(self.viewer, status=VerificationSubmission.Status.PENDING)
        me = self.api.get("/api/me/").data
        self.assertEqual(me["unlock"]["stage"], 1)
        self.assertEqual(me["unlock"]["identify_status"], "pending")
        self.assertEqual(me["unlock"]["next_step"]["key"], "identify_pending")
        self.assertIs(self.api.get(f"/api/profiles/{self.target.pk}/").data["viewer_photo_blurred"], True)

        # 本人確認差し戻し（rejected）
        _approve_identity(self.viewer, status=VerificationSubmission.Status.REJECTED)
        me = self.api.get("/api/me/").data
        self.assertEqual(me["unlock"]["stage"], 1)
        self.assertEqual(me["unlock"]["identify_status"], "rejected")
        self.assertEqual(me["unlock"]["next_step"]["key"], "identify_rejected")
        self.assertIs(self.api.get(f"/api/profiles/{self.target.pk}/").data["viewer_photo_blurred"], True)

        # 本人確認承認（approved）→ Lv2
        _approve_identity(self.viewer, status=VerificationSubmission.Status.APPROVED)
        me = self.api.get("/api/me/").data
        self.assertEqual(me["unlock"]["stage"], 2)
        self.assertIs(me["unlock"]["is_verified"], True)
        self.assertEqual(me["unlock"]["identify_status"], "approved")
        self.assertIsNone(me["unlock"]["next_step"])
        self.assertEqual(
            me["unlock"]["capabilities"],
            {
                "can_browse": True,
                "can_like": True,
                "can_message": True,
                "can_view_clear_photos": True,
                "can_view_plus_profile": True,
            },
        )
        self.assertIs(self.api.get(f"/api/profiles/{self.target.pk}/").data["viewer_photo_blurred"], False)

    def test_unlock_is_not_exposed_on_other_member_serializers(self):
        Match.objects.create(from_user=self.viewer, to_user=self.target, status="matched")
        detail = self.api.get(f"/api/profiles/{self.target.pk}/").data
        self.assertNotIn("unlock", detail)
        match_partner = self.api.get("/api/matches/").data["results"][0]["partner"]
        self.assertNotIn("unlock", match_partner)


# ====================================================================== #
# API 堅牢性（不正クエリパラメータ・存在しないID・設定衛生）回帰テスト
# ====================================================================== #
class APIRobustnessTestCase(LocalMediaTestCase):
    def setUp(self):
        self.viewer = User.objects.create_user(username="robust-viewer")
        self.api = APIClient()
        self.api.force_authenticate(user=self.viewer)

    def test_profiles_rejects_invalid_numeric_query_params_without_500(self):
        bad_queries = [
            {"age_min": "abc"},
            {"age_max": "-1"},
            {"age_min": "9999"},
            {"lciq_min": "abc"},
            {"lciq_min": "-5"},
            {"lciq_max": "1000"},
            {"radius": "-5", "lat": "35.6", "lon": "139.7"},
            {"radius": "nan", "lat": "35.6", "lon": "139.7"},
            {"radius": "inf", "lat": "35.6", "lon": "139.7"},
            {"radius": "10", "lat": "999", "lon": "139.7"},
            {"radius": "10", "lat": "35.6", "lon": "-999"},
            {"radius": "abc", "lat": "35.6", "lon": "139.7"},
        ]
        for params in bad_queries:
            res = self.api.get("/api/profiles/", params)
            self.assertEqual(res.status_code, 400, f"params={params} -> {res.status_code}")
            self.assertEqual(res.data.get("code"), "INVALID_PARAM")
            self.assertIn("detail", res.data)

        for bad_page in ("abc", "9999"):
            res = self.api.get("/api/profiles/", {"page": bad_page})
            self.assertEqual(res.status_code, 404)

    def test_profiles_lciq_filter_works(self):
        low = User.objects.create_user(username="lciq-low")
        low.userprofile.lciq_score = 70
        low.userprofile.save(update_fields=["lciq_score"])

        high = User.objects.create_user(username="lciq-high")
        high.userprofile.lciq_score = 115
        high.userprofile.save(update_fields=["lciq_score"])

        res = self.api.get("/api/profiles/", {"lciq_min": "100", "lciq_max": "130"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual([r["id"] for r in res.data["results"]], [high.pk])

    def test_matches_and_likes_sent_reject_invalid_id_filters_without_500(self):
        for url, key in (("/api/matches/", "partner_id"), ("/api/likes/sent/", "to_user_id")):
            for bad in ("abc", "0", "-3"):
                res = self.api.get(url, {key: bad})
                self.assertEqual(res.status_code, 400, f"{url}?{key}={bad}")
                self.assertEqual(res.data.get("code"), "INVALID_PARAM")

    def test_nonexistent_user_endpoints_return_404_not_500(self):
        ghost = 999999
        self.assertEqual(self.api.get(f"/api/profiles/{ghost}/").status_code, 404)
        self.assertEqual(self.api.get(f"/api/chats/{ghost}/messages/").status_code, 404)
        self.assertEqual(
            self.api.post(f"/api/chats/{ghost}/messages/", {"text": "hi"}, format="json").status_code,
            404,
        )
        self.assertEqual(self.api.post("/api/like/", {"user_id": ghost}, format="json").status_code, 404)
        self.assertEqual(self.api.post(f"/api/block/{ghost}/toggle/").status_code, 404)
        self.assertEqual(self.api.post(f"/api/footprints/{ghost}/touch/").status_code, 404)

    def test_reports_sent_query_count_is_constant(self):
        def add_reports(count, start):
            for i in range(start, start + count):
                target = User.objects.create_user(username=f"rep-target-{i}")
                ProfilePhoto.objects.create(user=target, image=f"profiles/r{i}.jpg", order=0)
                Report.objects.create(reporter=self.viewer, reported=target, reason="spam")

        add_reports(2, 1)
        self.api.get("/api/reports/sent/")  # warm-up
        with CaptureQueriesContext(connection) as small:
            self.assertEqual(self.api.get("/api/reports/sent/").status_code, 200)

        add_reports(6, 3)
        with CaptureQueriesContext(connection) as large:
            res = self.api.get("/api/reports/sent/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["count"], 8)
        self.assertEqual(len(small.captured_queries), len(large.captured_queries))

    def test_settings_security_hygiene(self):
        from django.conf import settings as django_settings
        self.assertFalse(django_settings.ACCOUNT_LOGOUT_ON_GET)
        self.assertIn("default", django_settings.STORAGES)
        self.assertIn("staticfiles", django_settings.STORAGES)


# ====================================================================== #
# 信頼ランク（trust_tier）＆ セキュリティ徹底強化 回帰テスト
# ====================================================================== #
class TrustTierTestCase(LocalMediaTestCase):
    def setUp(self):
        self.member = User.objects.create_user(username="trust-member")
        self.viewer = User.objects.create_user(username="trust-viewer")
        self.member_api = APIClient()
        self.member_api.force_authenticate(user=self.member)
        self.viewer_api = APIClient()
        self.viewer_api.force_authenticate(user=self.viewer)

    def _check_all_views(self, expected_tier, expected_label):
        me = self.member_api.get("/api/me/").data
        self.assertEqual(me["trust_tier"], expected_tier)
        self.assertEqual(me["trust_label"], expected_label)
        self.assertEqual(me["unlock"]["trust_tier"], expected_tier)

        detail = self.viewer_api.get(f"/api/profiles/{self.member.pk}/").data
        self.assertEqual(detail["trust_tier"], expected_tier)
        self.assertEqual(detail["trust_label"], expected_label)
        # 他会員ペイロードに審査状態・unlock は一切露出しない
        self.assertNotIn("identify_status", detail)
        self.assertNotIn("unlock", detail)

        listing = self.viewer_api.get("/api/profiles/").data["results"]
        row = next(r for r in listing if r["id"] == self.member.pk)
        self.assertEqual(row["trust_tier"], expected_tier)
        self.assertEqual(row["trust_label"], expected_label)
        return me

    def test_trust_tier_four_levels_and_unlock_hints(self):
        # 1) none（基本プロフ未完了）
        me = self._check_all_views("none", "")
        self.assertIsNotNone(me["unlock"]["trust_next_hint"])

        # 2) navy（基本プロフ完了）
        prof = self.member.userprofile
        prof.nickname = "ゴールド太郎"
        prof.gender = "male"
        prof.date_of_birth = date(1992, 4, 1)
        prof.main_area = "東京都 港区"
        prof.bio = "真剣にパートナーを探しています。"
        prof.save()
        me = self._check_all_views("navy", "プロフィール入力済")
        self.assertIn("LCIQ", me["unlock"]["trust_next_hint"])

        # pending の身分証だけでは coral にならない
        _approve_identity(self.member, status=VerificationSubmission.Status.PENDING)
        prof.lciq_score = 110
        prof.save(update_fields=["lciq_score"])
        self._check_all_views("navy", "プロフィール入力済")

        # 3) coral（基本プロフ + LCIQ + 本人確認承認）
        _approve_identity(self.member, status=VerificationSubmission.Status.APPROVED)
        me = self._check_all_views("coral", "LCIQ・本人確認済")
        self.assertIn("独身証明書", me["unlock"]["trust_next_hint"])

        # 4) gold（+ 独身証明承認）
        _approve_identity(self.member, status=VerificationSubmission.Status.APPROVED, doc_type="single")
        me = self._check_all_views("gold", "独身証明・フル確認済")
        self.assertIsNone(me["unlock"]["trust_next_hint"])

        # ChatThreadsAPI (UserBriefSerializer) でも gold が返る
        Message.objects.create(sender=self.member, receiver=self.viewer, text="よろしく")
        threads = self.viewer_api.get("/api/chats/").data["results"]
        self.assertEqual(threads[0]["partner"]["trust_tier"], "gold")
        self.assertEqual(threads[0]["partner"]["trust_label"], "独身証明・フル確認済")

    def test_footprints_query_count_remains_constant_with_trust_tier(self):
        def add_footprints(count, start):
            for i in range(start, start + count):
                u = User.objects.create_user(username=f"fp-trust-{i}")
                u.userprofile.nickname = f"足跡{i}"
                u.userprofile.gender = "female"
                u.userprofile.date_of_birth = date(1994, 1, 1)
                u.userprofile.main_area = "東京"
                u.userprofile.bio = "こんにちは"
                u.userprofile.lciq_score = 100
                u.userprofile.save()
                _approve_identity(u)
                _approve_identity(u, doc_type="single")
                Footprint.objects.create(from_user=u, to_user=self.viewer)

        add_footprints(2, 1)
        self.viewer_api.get("/api/footprints/")
        with CaptureQueriesContext(connection) as small:
            self.assertEqual(self.viewer_api.get("/api/footprints/").status_code, 200)

        add_footprints(6, 3)
        with CaptureQueriesContext(connection) as large:
            res = self.viewer_api.get("/api/footprints/")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(all(r["from_user"]["trust_tier"] == "gold" for r in res.data["results"]))
        self.assertEqual(len(small.captured_queries), len(large.captured_queries))


class SecurityHardeningTestCase(LocalMediaTestCase):
    def setUp(self):
        cache.clear()
        self.alice = User.objects.create_user(username="sec-alice")
        self.bob = User.objects.create_user(username="sec-bob")
        self.api = APIClient()
        self.api.force_authenticate(user=self.alice)

    def test_spoofed_non_image_upload_rejected_on_all_upload_endpoints(self):
        spoofed_payloads = [
            SimpleUploadedFile("evil.jpg", b"<html><script>alert(1)</script></html>", content_type="image/jpeg"),
            SimpleUploadedFile("evil.png", b"<svg onload=alert(1)></svg>", content_type="image/png"),
            SimpleUploadedFile("empty.jpg", b"", content_type="image/jpeg"),
        ]
        for upload in spoofed_payloads:
            for endpoint, extra in (
                ("/api/me/photos/", {}),
                ("/api/me/avatar/", {}),
                ("/api/me/lciq-image/", {}),
                ("/api/verifications/", {"doc_type": "identify"}),
            ):
                upload.seek(0)
                res = self.api.post(endpoint, {**extra, "image": upload}, format="multipart")
                self.assertEqual(res.status_code, 400, f"{endpoint} accepted spoofed {upload.name}")

    def test_blocked_user_cut_off_from_all_interaction_endpoints(self):
        _approve_identity(self.alice)
        Match.objects.create(from_user=self.alice, to_user=self.bob, status="matched")
        Block.objects.create(blocker=self.bob, blocked=self.alice)

        self.assertEqual(self.api.get(f"/api/profiles/{self.bob.pk}/").status_code, 404)
        self.assertEqual(self.api.post("/api/like/", {"user_id": self.bob.pk}, format="json").status_code, 404)
        self.assertEqual(self.api.get(f"/api/chats/{self.bob.pk}/messages/").status_code, 403)
        self.assertEqual(
            self.api.post(f"/api/chats/{self.bob.pk}/messages/", {"text": "hi"}, format="json").status_code,
            403,
        )
        self.assertEqual(self.api.post(f"/api/footprints/{self.bob.pk}/touch/").status_code, 403)
        rec_ids = [r["id"] for r in self.api.get("/api/recommendations/").data["items"]]
        self.assertNotIn(self.bob.pk, rec_ids)

    def test_idor_prevents_access_to_others_photos_verifications_and_payments(self):
        from payments.models import Payment

        bob_photo = ProfilePhoto.objects.create(user=self.bob, image="profiles/bob.jpg", order=0)
        bob_verif = VerificationSubmission.objects.create(user=self.bob, doc_type="identify")
        Payment.objects.create(
            user=self.bob,
            plan="standard_1m",
            checkout_session_id="cs_test_bob_only_session",
        )

        self.assertEqual(self.api.delete(f"/api/me/photos/{bob_photo.pk}/").status_code, 404)
        self.assertEqual(
            self.api.post("/api/me/photos/reorder/", {"ordered_ids": [bob_photo.pk]}, format="json").status_code,
            400,
        )
        self.assertEqual(self.api.delete(f"/api/verifications/{bob_verif.pk}/").status_code, 404)
        status_res = self.api.get("/api/payments/status/", {"session_id": "cs_test_bob_only_session"})
        self.assertEqual(status_res.status_code, 200)
        self.assertEqual(status_res.data["status"], "pending")

    def test_input_length_limits_enforced_on_bio_and_custom_fields(self):
        bio_res = self.api.patch("/api/me/", {"bio": "あ" * 2001}, format="json")
        self.assertEqual(bio_res.status_code, 400)
        self.assertIn("bio", bio_res.data)

        field = ProfileField.objects.create(field_key="long-test", field_label="長文", field_type="text")
        cf_res = self.api.patch("/api/me/custom-fields/", {field.field_key: "x" * 1001}, format="json")
        self.assertEqual(cf_res.status_code, 400)
        self.assertEqual(cf_res.data.get("code"), "VALUE_TOO_LONG")

    def test_deactivated_user_rejected_on_footprint_and_report(self):
        retired = User.objects.create_user(username="sec-retired", is_active=False)
        self.assertEqual(self.api.post(f"/api/footprints/{retired.pk}/touch/").status_code, 404)
        self.assertEqual(
            self.api.post(
                "/api/reports/",
                {"reported_id": retired.pk, "reason": "spam"},
                format="json",
            ).status_code,
            404,
        )


# ====================================================================== #
# 本番準備自動診断コマンド（check_production_readiness）テスト
# ====================================================================== #
class ProductionReadinessCommandTestCase(TestCase):
    def _safe_settings(self, **overrides):
        base = {
            "DEBUG": False,
            "SECRET_KEY": "p" * 48,
            "ALLOWED_HOSTS": ["api.exmatch.jp"],
            "FRONTEND_BASE_URL": "https://exmatch.jp",
            "CORS_ALLOWED_ORIGINS": ["https://exmatch.jp"],
            "CSRF_TRUSTED_ORIGINS": ["https://api.exmatch.jp", "https://exmatch.jp"],
            "STORAGES": {
                "default": {"BACKEND": "cloudinary_storage.storage.MediaCloudinaryStorage"},
                "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
            },
            "CLOUDINARY_STORAGE": {
                "CLOUD_NAME": "prod-cloud",
                "API_KEY": "prod-key",
                "API_SECRET": "prod-secret",
            },
            "STRIPE_PUBLIC_KEY": "pk_live_1234567890",
            "STRIPE_SECRET_KEY": "sk_live_1234567890",
            "STRIPE_ENDPOINT_SECRET": "whsec_prod_1234567890",
            "OPTION_DISCOUNT_ACTIVE": True,
            "STRIPE_PRICE_IDS": {
                "standard_1m": "price_live_1m",
                "standard_3m": "price_live_3m",
                "standard_6m": "price_live_6m",
                "standard_12m": "price_live_12m",
                "plus_1m_half": "price_live_p1",
                "plus_3m_half": "price_live_p3",
                "plus_6m_half": "price_live_p6",
                "plus_12m_half": "price_live_p12",
            },
            "EMAIL_BACKEND": "post_office.EmailBackend",
            "DEFAULT_FROM_EMAIL": "EXMATCH <no-reply@exmatch.jp>",
            "ACCOUNT_LOGOUT_ON_GET": False,
            "ACCOUNT_DEFAULT_HTTP_PROTOCOL": "https",
            "SESSION_COOKIE_SECURE": True,
            "CSRF_COOKIE_SECURE": True,
            "SECURE_HSTS_SECONDS": 31536000,
        }
        base.update(overrides)
        return base

    def test_safe_production_settings_pass_even_with_strict(self):
        out = StringIO()
        with (
            override_settings(**self._safe_settings()),
            patch("core.management.commands.check_production_readiness.MigrationExecutor") as mock_exec,
            patch(
                "core.management.commands.check_production_readiness._default_db_engine",
                return_value="django.db.backends.postgresql",
            ),
        ):
            mock_exec.return_value.migration_plan.return_value = []
            call_command("check_production_readiness", strict=True, stdout=out)
        text = out.getvalue()
        self.assertIn("FAIL=0", text)
        self.assertIn("WARN=0", text)

    def test_dangerous_debug_and_secret_key_fail(self):
        out = StringIO()
        with override_settings(**self._safe_settings(DEBUG=True, SECRET_KEY="insecure-dev-key")):
            with self.assertRaises(CommandError):
                call_command("check_production_readiness", stdout=out)
        text = out.getvalue()
        self.assertIn("[FAIL] (DEBUG)", text)
        self.assertIn("[FAIL] (SECRET_KEY)", text)

    def test_live_stripe_without_prices_or_webhook_fails(self):
        out = StringIO()
        with override_settings(
            **self._safe_settings(
                STRIPE_SECRET_KEY="sk_live_missing_prices",
                STRIPE_ENDPOINT_SECRET="",
                STRIPE_PRICE_IDS={},
            )
        ):
            with self.assertRaises(CommandError):
                call_command("check_production_readiness", stdout=out)
        text = out.getvalue()
        self.assertIn("[FAIL] (STRIPE_WEBHOOK)", text)
        self.assertIn("[FAIL] (STRIPE_PRICES)", text)

    def test_stripe_test_key_warns_and_fails_only_in_strict_mode(self):
        out = StringIO()
        with (
            override_settings(**self._safe_settings(STRIPE_SECRET_KEY="sk_test_123")),
            patch("core.management.commands.check_production_readiness.MigrationExecutor") as mock_exec,
            patch(
                "core.management.commands.check_production_readiness._default_db_engine",
                return_value="django.db.backends.postgresql",
            ),
        ):
            mock_exec.return_value.migration_plan.return_value = []
            call_command("check_production_readiness", stdout=out)
            self.assertIn("[WARN] (STRIPE)", out.getvalue())
            with self.assertRaises(CommandError):
                call_command("check_production_readiness", strict=True, stdout=StringIO())

    def test_unapplied_migrations_fail(self):
        from types import SimpleNamespace

        out = StringIO()
        fake_migration = SimpleNamespace(app_label="core", name="9999_pending")
        with (
            override_settings(**self._safe_settings()),
            patch("core.management.commands.check_production_readiness.MigrationExecutor") as mock_exec,
        ):
            mock_exec.return_value.migration_plan.return_value = [(fake_migration, False)]
            with self.assertRaises(CommandError):
                call_command("check_production_readiness", stdout=out)
        self.assertIn("[FAIL] (MIGRATIONS)", out.getvalue())
