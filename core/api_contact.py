from logging import getLogger
from smtplib import SMTPException

from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework import serializers, status
from rest_framework.response import Response
from django.conf import settings
from django.core.mail import EmailMessage
from django.db import DatabaseError, transaction
from django.template.loader import render_to_string
from django.utils import timezone
from post_office import mail as queued_mail

logger = getLogger(__name__)

SUBJECT_CHOICES = (
    ("general", "ご意見・ご要望"),
    ("bug",     "不具合の報告"),
    ("billing", "決済/課金について"),
    ("other",   "その他"),
)

class ContactSerializer(serializers.Serializer):
    email   = serializers.EmailField()
    name    = serializers.CharField(max_length=100)
    subject = serializers.ChoiceField(choices=SUBJECT_CHOICES)
    message = serializers.CharField(max_length=2000)

class ContactAPI(APIView):
    permission_classes = [AllowAny]          # 未ログインもOK
    throttle_scope = "contact"

    def post(self, request):
        ser = ContactSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data

        subject_label = dict(SUBJECT_CHOICES).get(d["subject"], d["subject"])
        ctx = { **d, "subject_label": subject_label, "now": timezone.now() }

        # テンプレは既存のものを再利用（なければ簡易本文でもOK）
        body_admin = render_to_string("emails/contact_admin.txt", ctx)
        body_user  = render_to_string("emails/contact_user.txt",  ctx)

        admin = EmailMessage(
            subject=f"[問い合わせ] {subject_label}",
            body=body_admin,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[settings.CONTACT_EMAIL],
            reply_to=[d["email"]],
        )
        user = EmailMessage(
            subject="【EXMATCH】お問い合わせを受け付けました",
            body=body_user,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[d["email"]],
        )

        if settings.EMAIL_BACKEND == "post_office.EmailBackend":
            try:
                with transaction.atomic():
                    for message in (admin, user):
                        queued_mail.send(
                            recipients=message.to,
                            sender=message.from_email,
                            subject=message.subject,
                            message=message.body,
                            headers={"Reply-To": d["email"]} if message is admin else None,
                            priority="medium",
                        )
            except DatabaseError:
                logger.error("Contact notification could not be queued")
                return Response({"ok": False}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
            return Response({"ok": True, "receipt_sent": False}, status=status.HTTP_200_OK)

        try:
            accepted = admin.send()
        except (SMTPException, OSError):
            logger.error("Contact notification delivery failed")
            accepted = 0
        if not accepted:
            return Response({"ok": False}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        try:
            receipt_sent = bool(user.send())
        except (SMTPException, OSError):
            logger.warning("Contact receipt delivery failed")
            receipt_sent = False

        return Response({"ok": True, "receipt_sent": receipt_sent}, status=status.HTTP_200_OK)
