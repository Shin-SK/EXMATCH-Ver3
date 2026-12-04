from unittest.mock import patch

from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model
from payments.models import ProcessedWebhookEvent, Payment

User = get_user_model()


class WebhookIdempotencyTestCase(TestCase):
    """Stripe webhook の冪等性テスト"""

    def setUp(self):
        self.user = User.objects.create_user(username="payuser", password="pass")

    def test_duplicate_event_id_rejected(self):
        """同一 event_id は2回目以降無視される"""
        ProcessedWebhookEvent.objects.create(
            event_id="evt_test_123",
            event_type="checkout.session.completed",
        )
        exists = ProcessedWebhookEvent.objects.filter(event_id="evt_test_123").exists()
        self.assertTrue(exists)

        # get_or_create で created=False になることを確認
        _, created = ProcessedWebhookEvent.objects.get_or_create(
            event_id="evt_test_123",
            defaults={"event_type": "checkout.session.completed"},
        )
        self.assertFalse(created)

    def test_unique_constraint_on_event_id(self):
        """event_id の unique 制約が効く"""
        ProcessedWebhookEvent.objects.create(
            event_id="evt_unique_test",
            event_type="checkout.session.completed",
        )
        from django.db import IntegrityError
        with self.assertRaises(IntegrityError):
            ProcessedWebhookEvent.objects.create(
                event_id="evt_unique_test",
                event_type="checkout.session.completed",
            )

    def test_unpaid_checkout_does_not_activate_plan(self):
        event = {
            "id": "evt_unpaid",
            "type": "checkout.session.completed",
            "data": {"object": {
                "id": "cs_unpaid",
                "client_reference_id": str(self.user.pk),
                "payment_status": "unpaid",
                "metadata": {"plan": "standard_1m"},
            }},
        }
        with patch("payments.views.stripe.Webhook.construct_event", return_value=event):
            response = self.client.post("/payments/webhook/", data=b"{}", content_type="application/json")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Payment.objects.filter(user=self.user).exists())

    def test_checkout_applies_entitlements_once_per_session(self):
        event = {
            "id": "evt_paid",
            "type": "checkout.session.completed",
            "data": {"object": {
                "id": "cs_test_paid",
                "client_reference_id": str(self.user.pk),
                "payment_status": "paid",
                "metadata": {"plan": "standard_3m", "option": "plus_3m"},
            }},
        }
        with patch("payments.views.stripe.Webhook.construct_event", return_value=event):
            first = self.client.post("/payments/webhook/", data=b"{}", content_type="application/json")
            profile = self.user.userprofile
            profile.refresh_from_db()
            original_expiry = profile.plan_expiry
            event["id"] = "evt_paid_duplicate_session"
            second = self.client.post("/payments/webhook/", data=b"{}", content_type="application/json")
        profile.refresh_from_db()
        self.assertEqual((first.status_code, second.status_code), (200, 200))
        self.assertEqual(Payment.objects.filter(user=self.user).count(), 1)
        self.assertEqual(profile.plan_expiry, original_expiry)
        self.assertTrue(profile.is_standard_plan())
        self.assertTrue(profile.has_option)

        from rest_framework.test import APIClient
        api = APIClient()
        api.force_authenticate(user=self.user)
        self.assertEqual(api.get("/api/payments/status/", {"session_id": "cs_test_paid"}).data["status"], "paid")
        other = User.objects.create_user(username="other-buyer")
        api.force_authenticate(user=other)
        self.assertEqual(api.get("/api/payments/status/", {"session_id": "cs_test_paid"}).data["status"], "pending")


    @override_settings(CAMPAIGN_BONUS_ACTIVE=False)
    def test_checkout_duration_keeps_purchased_bonus_after_campaign_ends(self):
        from dateutil.relativedelta import relativedelta
        from django.utils import timezone
        event = {
            "id": "evt_bonus",
            "type": "checkout.session.completed",
            "data": {"object": {
                "id": "cs_test_bonus",
                "client_reference_id": str(self.user.pk),
                "payment_status": "paid",
                "metadata": {"plan": "standard_3m", "plan_months": "4"},
            }},
        }
        before = timezone.now()
        with patch("payments.views.stripe.Webhook.construct_event", return_value=event):
            result = self.client.post("/payments/webhook/", data=b"{}", content_type="application/json")
        self.assertEqual(result.status_code, 200)
        self.user.userprofile.refresh_from_db()
        self.assertGreaterEqual(self.user.userprofile.plan_expiry, before + relativedelta(months=4))
