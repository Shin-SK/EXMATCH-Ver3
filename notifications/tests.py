from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from core.models import Block, Match, Message, Report, UserProfile, VerificationSubmission
from notifications.models import Notification
from notifications.utils import send_notification_email

User = get_user_model()


@patch("notifications.signals.send_notification_email")
class NotificationSignalTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username="notify-alice", email="alice@example.test")
        self.bob = User.objects.create_user(username="notify-bob", email="bob@example.test")

    def verbs(self, user):
        return list(Notification.objects.filter(user=user).values_list("verb", flat=True))

    def test_like_notifies_receiver_once(self, send):
        Match.objects.create(from_user=self.alice, to_user=self.bob, status="like")
        self.assertEqual(self.verbs(self.bob), ["like"])
        self.assertEqual(self.verbs(self.alice), [])
        self.assertEqual(send.call_args.kwargs["template"], "notify_like")

    def test_match_notifies_both_members_idempotently(self, send):
        match = Match.objects.create(from_user=self.alice, to_user=self.bob, status="matched")
        match.save()
        self.assertEqual(self.verbs(self.alice), ["match"])
        self.assertEqual(self.verbs(self.bob), ["match"])
        self.assertEqual(send.call_count, 2)

    def test_message_notifies_receiver(self, send):
        Message.objects.create(sender=self.alice, receiver=self.bob, text="hello")
        self.assertEqual(self.verbs(self.bob), ["message"])
        self.assertEqual(self.verbs(self.alice), [])

    def test_verification_lifecycle_notifications(self, send):
        submission = VerificationSubmission.objects.create(user=self.alice, doc_type="identify")
        submission = VerificationSubmission.objects.get(pk=submission.pk)
        submission.status = VerificationSubmission.Status.REJECTED
        submission.save()
        submission = VerificationSubmission.objects.get(pk=submission.pk)
        submission.status = VerificationSubmission.Status.APPROVED
        submission.save()
        self.assertEqual(
            sorted(self.verbs(self.alice)),
            ["verification_approved", "verification_rejected", "verification_uploaded"],
        )

    def test_legacy_id_doc_flag_does_not_send_identity_completed(self, send):
        # 旧カラム id_doc_verified は正本ではないため「本人確認完了」通知を出さない
        profile = UserProfile.objects.get(user=self.alice)
        profile.id_doc_verified = True
        profile.save()
        self.assertNotIn("id_doc_verified", self.verbs(self.alice))
        self.assertFalse(profile.is_verified)
        send.assert_not_called()

    def test_report_alerts_active_superusers_only(self, send):
        reviewer = User.objects.create_superuser(username="notify-reviewer", password="Synthetic!")
        User.objects.create_superuser(username="notify-retired", password="Synthetic!", is_active=False)
        with self.captureOnCommitCallbacks(execute=True):
            Report.objects.create(reporter=self.alice, reported=self.bob, reason="abuse")
        self.assertEqual(
            list(Notification.objects.filter(verb="new_report").values_list("user", flat=True)),
            [reviewer.pk],
        )
        self.assertEqual(send.call_args.kwargs["template"], "report_submitted")


class SendNotificationEmailTests(TestCase):
    @patch("notifications.utils.mail.send")
    def test_skips_missing_or_invalid_recipients(self, send):
        nobody = User.objects.create_user(username="no-mail")
        with self.assertLogs("notifications.utils", "INFO") as logs:
            self.assertFalse(send_notification_email(user=nobody, template="notify_like"))
            self.assertFalse(send_notification_email(to="not-an-address", subject="s", message="m"))
        self.assertTrue(any("invalid email" in line for line in logs.output))
        send.assert_not_called()

    @patch("notifications.utils.mail.send")
    def test_sends_template_to_user_address(self, send):
        member = User.objects.create_user(username="has-mail", email="member@example.test")
        self.assertTrue(send_notification_email(user=member, template="notify_like", context={"k": 1}))
        kwargs = send.call_args.kwargs
        self.assertEqual(kwargs["recipients"], ["member@example.test"])
        self.assertEqual(kwargs["template"], "notify_like")
        self.assertEqual(kwargs["context"], {"k": 1})

    @patch("notifications.utils.mail.send", side_effect=RuntimeError("smtp down"))
    def test_delivery_failure_is_swallowed(self, send):
        with self.assertLogs("notifications.utils", "ERROR"):
            self.assertFalse(send_notification_email(to="member@example.test", subject="s", message="m"))


@patch("notifications.signals.send_notification_email")
class NotificationAPITests(TestCase):
    def setUp(self):
        self.member = User.objects.create_user(username="api-member")
        self.partner = User.objects.create_user(username="api-partner")
        self.api = APIClient()
        self.api.force_authenticate(user=self.member)

    def test_unread_list_mark_read_and_read_all(self, send):
        Message.objects.create(sender=self.partner, receiver=self.member, text="one")
        Message.objects.create(sender=self.partner, receiver=self.member, text="two")
        Match.objects.create(from_user=self.partner, to_user=self.member, status="like")
        self.assertEqual(self.api.get("/api/notifications/unread/").data, {"unread": 2})

        listing = self.api.get("/api/notifications/").data
        self.assertEqual(listing["count"], 3)
        first = listing["results"][0]
        self.assertEqual(set(first), {"id", "verb", "text", "is_read", "created_at"})

        message_note = Notification.objects.filter(user=self.member, verb="message").first()
        response = self.api.post(f"/api/notifications/{message_note.pk}/read/")
        self.assertEqual(response.data, {"ok": True, "is_read": True})
        self.assertEqual(self.api.get("/api/notifications/unread/").data, {"unread": 1})

        self.assertEqual(self.api.post("/api/notifications/read-all/").status_code, 200)
        self.assertFalse(Notification.objects.filter(user=self.member, is_read=False).exists())

    def test_cannot_mark_other_members_notification(self, send):
        Message.objects.create(sender=self.member, receiver=self.partner, text="hi")
        foreign = Notification.objects.get(user=self.partner)
        self.assertEqual(self.api.post(f"/api/notifications/{foreign.pk}/read/").status_code, 404)
        foreign.refresh_from_db()
        self.assertFalse(foreign.is_read)

    def test_notification_text_uses_nickname_never_username(self, send):
        self.partner.userprofile.nickname = "パートナー花子"
        self.partner.userprofile.save(update_fields=["nickname"])
        Message.objects.create(sender=self.partner, receiver=self.member, text="こんにちは")
        Match.objects.create(from_user=self.partner, to_user=self.member, status="like")

        texts = [item["text"] for item in self.api.get("/api/notifications/").data["results"]]
        self.assertTrue(all("パートナー花子" in t for t in texts))
        self.assertTrue(all("api-partner" not in t for t in texts))

        # ニックネーム未設定時は「会員」にフォールバックし、username は出さない
        anon = User.objects.create_user(username="secret-login-id-99")
        Message.objects.create(sender=anon, receiver=self.member, text="hi")
        latest = self.api.get("/api/notifications/").data["results"][0]["text"]
        self.assertIn("会員", latest)
        self.assertNotIn("secret-login-id-99", latest)

    def test_notifications_exclude_blocked_and_deactivated_senders(self, send):
        other = User.objects.create_user(username="active-sender")
        Message.objects.create(sender=self.partner, receiver=self.member, text="from partner")
        Match.objects.create(from_user=self.partner, to_user=self.member, status="like")
        Message.objects.create(sender=other, receiver=self.member, text="from other")

        self.assertEqual(self.api.get("/api/notifications/unread/").data, {"unread": 2})
        self.assertEqual(self.api.get("/api/notifications/").data["count"], 3)

        # partner をブロックすると、partner のメッセージ/いいね通知は一覧・未読数から除外される
        Block.objects.create(blocker=self.member, blocked=self.partner)
        self.assertEqual(self.api.get("/api/notifications/unread/").data, {"unread": 1})
        self.assertEqual(self.api.get("/api/notifications/").data["count"], 1)

        # other が退会（is_active=False）した場合も除外される
        other.is_active = False
        other.save(update_fields=["is_active"])
        self.assertEqual(self.api.get("/api/notifications/unread/").data, {"unread": 0})
        self.assertEqual(self.api.get("/api/notifications/").data["count"], 0)
