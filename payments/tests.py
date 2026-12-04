from unittest.mock import patch

from django.test import TestCase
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
