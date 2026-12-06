# payments/views.py

import logging
import stripe
from django.db import transaction
from django.http import HttpResponse, HttpResponseBadRequest
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.shortcuts import redirect
from .models import Payment, ProcessedWebhookEvent
from core.models import UserProfile
from django.utils import timezone
from dateutil.relativedelta import relativedelta

logger = logging.getLogger(__name__)


PLAN_INFO = {
    "standard_1m":  {"base": 1,  "bonus": 0},
    "standard_3m":  {"base": 3,  "bonus": 1},
    "standard_6m":  {"base": 6,  "bonus": 2},
    "standard_12m": {"base": 12, "bonus": 3},
}


PLAN_PRICE = {
    "standard_1m":  "price_1RULAqF2VxVQdhvzNmvjRz2r",
    "standard_3m":  "price_1RULBvF2VxVQdhvzrMiGvso0",
    "standard_6m":  "price_1RULCHF2VxVQdhvzsTm6FEOh",
    "standard_12m": "price_1RULCcF2VxVQdhvzINZZl5J2",
}


OPTION_PRICE = {
    "plus_1m":  "price_1RULF5F2VxVQdhvzHBZWRc3k",
    "plus_3m":  "price_1RULauF2VxVQdhvzQzMvi6Bk",
    "plus_6m":  "price_1RULbEF2VxVQdhvzCMzwEIR4",
    "plus_12m": "price_1RULcOF2VxVQdhvz70SxEK2y",
}

OPTION_MONTHS = {"plus_1m": 1, "plus_3m": 3, "plus_6m": 6, "plus_12m": 12}


OPTION_PRICE_HALF = {
    "plus_1m":  "price_1RULgPF2VxVQdhvzGVbPEQ1H",
    "plus_3m":  "price_1RULgxF2VxVQdhvzvfswn8sQ",
    "plus_6m":  "price_1RULhKF2VxVQdhvz3qapsGo4",
    "plus_12m": "price_1RULhqF2VxVQdhvzimcNHgte",
}


class CheckoutPricesUnavailable(Exception):
    pass


def checkout_line_items(plan, option=None):
    test_mode = (settings.STRIPE_SECRET_KEY or "").startswith(("sk_test_", "rk_test_"))
    products = [(plan, PLAN_PRICE[plan])]
    if option:
        if settings.OPTION_DISCOUNT_ACTIVE:
            products.append((f"{option}_half", OPTION_PRICE_HALF[option]))
        else:
            products.append((option, OPTION_PRICE[option]))

    prices = []
    for key, sandbox_id in products:
        configured_id = settings.STRIPE_PRICE_IDS.get(key)
        price_id = configured_id or (sandbox_id if test_mode else "")
        if not price_id.startswith("price_"):
            raise CheckoutPricesUnavailable
        prices.append({"price": price_id, "quantity": 1})
    return prices


def checkout_metadata(plan, option=None):
    info = PLAN_INFO[plan]
    bonus_months = info["bonus"] if settings.CAMPAIGN_BONUS_ACTIVE else 0
    return {"plan": plan, "option": option or "", "plan_months": str(info["base"] + bonus_months)}


@csrf_exempt
def stripe_webhook(request):
    logger.info("Webhook hit at %s", timezone.now())

    payload = request.body
    sig_header = request.META.get("HTTP_STRIPE_SIGNATURE", "")
    event = None
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_ENDPOINT_SECRET
        )
    except Exception as e:
        logger.warning("Webhook construct_event error: %s, has_sig=%s", repr(e), bool(sig_header))
        return HttpResponse(status=400)

    event_id = event.get("id", "")
    if not event_id:
        return HttpResponseBadRequest("Missing event ID")
    event_type = event.get("type", "")

    if event_type not in {"checkout.session.completed", "checkout.session.async_payment_succeeded"}:
        return HttpResponse(status=200)

    # 冪等性チェック: 処理済みイベントなら即200返却
    if ProcessedWebhookEvent.objects.filter(event_id=event_id).exists():
        logger.info("Webhook event %s already processed, skipping", event_id)
        return HttpResponse(status=200)

    try:
        s = event["data"]["object"]
        session_id = s.get("id")
        if s.get("payment_status") != "paid":
            return HttpResponse(status=200)
        user_id = s.get("client_reference_id")
        logger.info("Webhook completed session=%s uid=%s", session_id, user_id)

        if not user_id or not session_id:
            return HttpResponseBadRequest("Missing checkout reference")

        User = get_user_model()
        user = User._base_manager.filter(id=user_id, is_active=True).first()
        if user is None:
            ProcessedWebhookEvent.objects.get_or_create(
                event_id=event_id,
                defaults={"event_type": event_type},
            )
            logger.warning("Webhook event %s skipped: user=%s missing or inactive", event_id, user_id)
            return HttpResponse(status=200)

        metadata = s.get("metadata") or {}
        plan = metadata.get("plan")
        option = metadata.get("option") or None

        info = PLAN_INFO.get(plan)
        if not info or (option and option not in OPTION_MONTHS):
            return HttpResponseBadRequest("Unknown checkout product")
        duration = metadata.get("plan_months") or checkout_metadata(plan)["plan_months"]
        if duration not in {str(info["base"]), str(info["base"] + info["bonus"])}:
            return HttpResponseBadRequest("Unknown checkout duration")
        total_months = int(duration)

        with transaction.atomic():
            # DB レベルで冪等性を保証（unique 制約で二重挿入を防止）
            _, created = ProcessedWebhookEvent.objects.get_or_create(
                event_id=event_id,
                defaults={"event_type": event_type},
            )
            if not created:
                logger.info("Webhook event %s already processed (race), skipping", event_id)
                return HttpResponse(status=200)

            prof = UserProfile.objects.select_for_update().get(user=user)
            now = timezone.now()
            effective_from = max(now, prof.plan_expiry or now)
            _, new_payment = Payment.objects.get_or_create(
                checkout_session_id=session_id,
                defaults={"user": user, "plan": plan, "option": option},
            )
            if not new_payment:
                return HttpResponse(status=200)

            prof.plan = "standard"
            prof.plan_expiry = effective_from + relativedelta(months=total_months)
            fields = ["plan", "plan_expiry"]
            if option:
                option_from = max(now, prof.option_expiry or now)
                prof.option_expiry = option_from + relativedelta(months=OPTION_MONTHS[option])
                fields.append("option_expiry")
            prof.save(update_fields=fields)

        logger.info("Webhook event %s processed: user=%s plan=%s months=%d", event_id, user_id, plan, total_months)
        return HttpResponse(status=200)
    except Exception as e:
        logger.error("Webhook handler error for event %s: %s", event_id, repr(e))
        return HttpResponse(status=500)

@login_required
def create_checkout_session(request):

    stripe.api_key = settings.STRIPE_SECRET_KEY

    if request.method != "POST":
        return redirect(f"{settings.FRONTEND_BASE_URL}/plan/checkout")

    if not settings.STRIPE_SECRET_KEY:
        return HttpResponse("現在、お支払いはご利用いただけません。", status=503)

    plan   = request.POST.get("plan")            # 例: standard_3m
    option = request.POST.get("option") or None  # 例: plus_3m

    if plan not in PLAN_INFO or (option and option not in OPTION_MONTHS):
        return HttpResponseBadRequest("Unknown checkout product")
    try:
        line_items = checkout_line_items(plan, option)
    except CheckoutPricesUnavailable:
        return HttpResponse("現在、お支払いはご利用いただけません。", status=503)

    session = stripe.checkout.Session.create(
        mode="payment",
        payment_method_types=["card"],
        customer_email=request.user.email,
        client_reference_id=str(request.user.id),
        line_items=line_items,
        success_url=request.build_absolute_uri(
            "/payments/success/?session_id={CHECKOUT_SESSION_ID}"
        ),
        cancel_url=request.build_absolute_uri("/payments/paymentform/"),
        metadata=checkout_metadata(plan, option),
    )
    return redirect(session.url, code=303)

def payment_success(request):
    # ここで session_id などを取り出し、
    # Stripeに問い合わせして Paymentを作る or サンクスページを返す
    session_id = request.GET.get('session_id')

    suffix = f"?session_id={session_id}" if session_id and session_id.isascii() and session_id.replace("_", "").isalnum() else ""
    return redirect(f"{settings.FRONTEND_BASE_URL}/plan/success{suffix}")
