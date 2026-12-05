from urllib.parse import urlencode

# core/views_auth.py
from django.conf import settings
from django.shortcuts import redirect
from dj_rest_auth.views import PasswordResetView
from allauth.account.models import EmailConfirmation, EmailConfirmationHMAC

def confirm_email_and_redirect(request, key):
    try:
        confirmation = EmailConfirmationHMAC.from_key(key)
        if confirmation is None:
            confirmation = EmailConfirmation.objects.get(key=key)
        if confirmation.confirm(request) is None:
            return redirect(f"{settings.FRONTEND_BASE_URL}/login?verified=0")
    except Exception:
        return redirect(f"{settings.FRONTEND_BASE_URL}/login?verified=0")
    return redirect(f"{settings.FRONTEND_BASE_URL}/login?verified=1&next=/search")

def redirect_password_reset(request, uidb64, token):
    fragment = urlencode({"uid": uidb64, "token": token})
    response = redirect(f"{settings.FRONTEND_BASE_URL}/password/reset#{fragment}")
    response["Referrer-Policy"] = "no-referrer"
    response["Cache-Control"] = "no-store"
    return response


class PasswordRecoveryView(PasswordResetView):
    throttle_scope = "dj_rest_auth_password_reset"
