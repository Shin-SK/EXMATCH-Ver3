# payments/api_views.py
import stripe
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

# 既存の価格テーブルを使い回し
from .models import Payment
from .views import PLAN_PRICE, OPTION_PRICE, OPTION_PRICE_HALF, checkout_metadata

class PaymentsCheckoutAPI(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if not settings.STRIPE_SECRET_KEY:
            return Response({"detail": "現在、お支払いはご利用いただけません。"}, status=503)
        stripe.api_key = settings.STRIPE_SECRET_KEY

        plan = request.data.get("plan")
        options = request.data.get("options") or []
        if isinstance(options, str):
            options = [options]
        if not isinstance(plan, str) or plan not in PLAN_PRICE:
            return Response({"detail": "invalid plan"}, status=status.HTTP_400_BAD_REQUEST)

        line_items = [{"price": PLAN_PRICE[plan], "quantity": 1}]

        # 割引中はハーフのテーブルを使用
        opt_table = OPTION_PRICE_HALF if getattr(settings, "OPTION_DISCOUNT_ACTIVE", False) else OPTION_PRICE
        if not isinstance(options, list) or len(options) > 1 or any(
            not isinstance(opt, str) or opt not in opt_table for opt in options
        ):
            return Response({"detail": "invalid option"}, status=status.HTTP_400_BAD_REQUEST)
        for opt in options:
            line_items.append({"price": opt_table[opt], "quantity": 1})

        session = stripe.checkout.Session.create(
            mode="payment",
            payment_method_types=["card"],
            customer_email=request.user.email or None,
            client_reference_id=str(request.user.id),
            line_items=line_items,
            success_url=f"{settings.FRONTEND_BASE_URL}/plan/success?session_id={{CHECKOUT_SESSION_ID}}",
            cancel_url=f"{settings.FRONTEND_BASE_URL}/plan/checkout",
            metadata=checkout_metadata(plan, options[0] if options else None),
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
