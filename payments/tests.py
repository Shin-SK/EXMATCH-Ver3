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

    def test_webhook_returns_200_for_missing_or_deactivated_user(self):
        # 存在しないユーザーIDでも 500 にならず 200 を返しイベントを記録してリトライループを防ぐ
        missing_event = {
            "id": "evt_missing_user",
            "type": "checkout.session.completed",
            "data": {"object": {
                "id": "cs_missing_user",
                "client_reference_id": "99999999",
                "payment_status": "paid",
                "metadata": {"plan": "standard_1m"},
            }},
        }
        with patch("payments.views.stripe.Webhook.construct_event", return_value=missing_event):
            res_missing = self.client.post("/payments/webhook/", data=b"{}", content_type="application/json")
        self.assertEqual(res_missing.status_code, 200)
        self.assertTrue(ProcessedWebhookEvent.objects.filter(event_id="evt_missing_user").exists())

        # 退会済み（is_active=False）ユーザーでも 200 を返し決済を反映しない
        retired = User.objects.create_user(username="retired-buyer", is_active=False)
        retired_event = {
            "id": "evt_retired_user",
            "type": "checkout.session.completed",
            "data": {"object": {
                "id": "cs_retired_user",
                "client_reference_id": str(retired.pk),
                "payment_status": "paid",
                "metadata": {"plan": "standard_1m"},
            }},
        }
        with patch("payments.views.stripe.Webhook.construct_event", return_value=retired_event):
            res_retired = self.client.post("/payments/webhook/", data=b"{}", content_type="application/json")
        self.assertEqual(res_retired.status_code, 200)
        self.assertTrue(ProcessedWebhookEvent.objects.filter(event_id="evt_retired_user").exists())
        self.assertFalse(Payment.objects.filter(user=retired).exists())


class CheckoutOfferTestCase(TestCase):
    def setUp(self):
        from rest_framework.test import APIClient

        self.client = APIClient()
        self.client.force_authenticate(User.objects.create_user(username="offer-member"))
        self.url = "/api/payments/checkout/"

    def test_guest_can_read_offers_but_cannot_create_checkout(self):
        from rest_framework.test import APIClient

        guest = APIClient()
        self.assertEqual(guest.get(self.url).status_code, 200)
        self.assertEqual(guest.post(self.url, {"plan": "standard_3m"}).status_code, 401)

    @override_settings(CAMPAIGN_BONUS_ACTIVE=False, OPTION_DISCOUNT_ACTIVE=False)
    def test_catalog_reflects_disabled_promotions(self):
        offer = self.client.get(self.url).data
        self.assertEqual(offer["version"], "0-0")
        self.assertEqual(offer["bonus_months"]["standard_3m"], 0)
        self.assertFalse(offer["option_discount"])

    @override_settings(STRIPE_SECRET_KEY="sk_test_fixture", CAMPAIGN_BONUS_ACTIVE=False, OPTION_DISCOUNT_ACTIVE=True)
    @patch("payments.api_views.stripe.checkout.Session.create")
    def test_stale_promotion_is_rejected_before_creating_session(self, create_session):
        response = self.client.post(
            self.url, {"plan": "standard_3m", "offer_version": "1-1"}, format="json",
        )
        self.assertEqual(response.status_code, 409)
        create_session.assert_not_called()

    @override_settings(STRIPE_SECRET_KEY="sk_test_fixture", CAMPAIGN_BONUS_ACTIVE=True, OPTION_DISCOUNT_ACTIVE=False)
    @patch("payments.api_views.stripe.checkout.Session.create")
    def test_current_offer_matches_the_requested_stripe_price_and_entitlement(self, create_session):
        from payments.views import OPTION_PRICE

        create_session.return_value.url = "https://example.test/checkout"
        offer = self.client.get(self.url).data
        self.assertEqual(offer["bonus_months"]["standard_3m"], 1)
        response = self.client.post(
            self.url,
            {"plan": "standard_3m", "options": ["plus_3m"], "offer_version": offer["version"]},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(create_session.call_args.kwargs["metadata"]["plan_months"], "4")
        self.assertEqual(create_session.call_args.kwargs["line_items"][1]["price"], OPTION_PRICE["plus_3m"])

    @override_settings(STRIPE_SECRET_KEY="sk_live_fixture", STRIPE_PRICE_IDS={})
    @patch("payments.api_views.stripe.checkout.Session.create")
    def test_live_checkout_requires_configured_price_ids(self, create_session):
        response = self.client.post(self.url, {"plan": "standard_3m"}, format="json")
        self.assertEqual(response.status_code, 503)
        create_session.assert_not_called()

    @override_settings(
        STRIPE_SECRET_KEY="sk_live_fixture",
        STRIPE_PRICE_IDS={"standard_3m": "price_live_plan", "plus_3m_half": "price_live_discount"},
        OPTION_DISCOUNT_ACTIVE=True,
    )
    @patch("payments.api_views.stripe.checkout.Session.create")
    def test_live_checkout_uses_configured_plan_and_discount_price_ids(self, create_session):
        create_session.return_value.url = "https://example.test/checkout"
        response = self.client.post(
            self.url, {"plan": "standard_3m", "options": ["plus_3m"]}, format="json",
        )
        self.assertEqual(response.status_code, 201)
        items = create_session.call_args.kwargs["line_items"]
        self.assertEqual([item["price"] for item in items], ["price_live_plan", "price_live_discount"])

    @override_settings(FRONTEND_BASE_URL="https://frontend.example.test")
    def test_legacy_checkout_link_uses_the_current_plan_page(self):
        self.client.force_login(User.objects.get(username="offer-member"))
        response = self.client.get("/payments/paymentform/")
        self.assertRedirects(
            response, "https://frontend.example.test/plan/checkout", fetch_redirect_response=False,
        )


class CheckoutStripeErrorHandlingTests(TestCase):
    @override_settings(STRIPE_SECRET_KEY="sk_test_dummy")
    @patch("payments.api_views.stripe.checkout.Session.create")
    def test_stripe_error_returns_503_without_500_traceback(self, create_session):
        import stripe
        from rest_framework.test import APIClient

        create_session.side_effect = stripe.error.APIConnectionError("network down")
        user = User.objects.create_user(username="stripe-err-user", email="u@example.test")
        client = APIClient()
        client.force_authenticate(user=user)
        res = client.post("/api/payments/checkout/", {"plan": "standard_1m"}, format="json")
        self.assertEqual(res.status_code, 503)
        self.assertIn("detail", res.data)

    def test_checkout_throttle_scope_applies_only_to_post_and_admin_registered(self):
        from django.contrib import admin
        from rest_framework.test import APIRequestFactory
        from payments.api_views import PaymentsCheckoutAPI

        factory = APIRequestFactory()
        view = PaymentsCheckoutAPI()
        view.request = factory.get("/api/payments/checkout/")
        self.assertEqual(view.get_throttles(), [])
        view.request = factory.post("/api/payments/checkout/")
        self.assertEqual(view.throttle_scope, "checkout")
        self.assertGreaterEqual(len(view.get_throttles()), 1)

        # ProcessedWebhookEvent は管理画面に読み取り専用で登録済み
        self.assertIn(ProcessedWebhookEvent, admin.site._registry)
        webhook_admin = admin.site._registry[ProcessedWebhookEvent]
        self.assertFalse(webhook_admin.has_add_permission(None))
        self.assertFalse(webhook_admin.has_change_permission(None))
        self.assertFalse(webhook_admin.has_delete_permission(None))
