# payments/api_views.py
from collections.abc import Mapping
import stripe
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

# 既存の価格テーブルを使い回し
from .models import Payment
from .views import PLAN_INFO, OPTION_MONTHS, CheckoutPricesUnavailable, checkout_line_items, checkout_metadata

def checkout_offer_version():
    return f"{int(settings.CAMPAIGN_BONUS_ACTIVE)}-{int(settings.OPTION_DISCOUNT_ACTIVE)}"


class PaymentsCheckoutAPI(APIView):
    permission_classes = [IsAuthenticated]
    throttle_scope = "checkout"

    def get_permissions(self):
        if self.request.method in {"GET", "HEAD"}:
            return [AllowAny()]
        return super().get_permissions()

    def get_throttles(self):
        if self.request.method in {"GET", "HEAD"}:
            return []
        return super().get_throttles()

    def get(self, request):
        return Response({
            "bonus_months": {
                plan: info["bonus"] if settings.CAMPAIGN_BONUS_ACTIVE else 0
                for plan, info in PLAN_INFO.items()
            },
            "option_discount": settings.OPTION_DISCOUNT_ACTIVE,
            "version": checkout_offer_version(),
        })

    def post(self, request):
        if not settings.STRIPE_SECRET_KEY:
            return Response({"detail": "現在、お支払いはご利用いただけません。"}, status=503)
        if not isinstance(request.data, Mapping):
            return Response({"detail": "購入内容を確認してください。"}, status=status.HTTP_400_BAD_REQUEST)
        offer_version = request.data.get("offer_version")
        if offer_version is not None and offer_version != checkout_offer_version():
            return Response({"detail": "購入条件が変更されました。"}, status=status.HTTP_409_CONFLICT)
        stripe.api_key = settings.STRIPE_SECRET_KEY

        plan = request.data.get("plan")
        options = request.data.get("options") or []
        if isinstance(options, str):
            options = [options]
        if not isinstance(plan, str) or plan not in PLAN_INFO:
            return Response({"detail": "invalid plan"}, status=status.HTTP_400_BAD_REQUEST)

        if not isinstance(options, list) or len(options) > 1 or any(
            not isinstance(opt, str) or opt not in OPTION_MONTHS for opt in options
        ):
            return Response({"detail": "invalid option"}, status=status.HTTP_400_BAD_REQUEST)
        option = options[0] if options else None
        try:
            line_items = checkout_line_items(plan, option)
        except CheckoutPricesUnavailable:
            return Response({"detail": "現在、お支払いはご利用いただけません。"}, status=503)

        try:
            session = stripe.checkout.Session.create(
                mode="payment",
                payment_method_types=["card"],
                customer_email=request.user.email or None,
                client_reference_id=str(request.user.id),
                line_items=line_items,
                success_url=f"{settings.FRONTEND_BASE_URL}/plan/success?session_id={{CHECKOUT_SESSION_ID}}",
                cancel_url=f"{settings.FRONTEND_BASE_URL}/plan/checkout",
                metadata=checkout_metadata(plan, option),
            )
        except stripe.error.StripeError:
            return Response(
                {"detail": "決済サービスへの接続に失敗しました。時間をおいて再度お試しください。"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response({"url": session.url}, status=status.HTTP_201_CREATED)


class PaymentStatusAPI(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        session_id = request.query_params.get("session_id", "")
        if not session_id.startswith("cs_") or len(session_id) > 255:
            return Response({"detail": "決済情報をご確認ください。"}, status=400)
        paid = Payment.objects.filter(user=request.user, checkout_session_id=session_id).exists()
        return Response({"status": "paid" if paid else "pending"})
