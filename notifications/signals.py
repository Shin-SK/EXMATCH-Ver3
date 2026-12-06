from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from django.contrib.contenttypes.models import ContentType
from django.contrib.auth import get_user_model

from core.models import Match, Message, UserProfile, VerificationSubmission, Report
from notifications.models import Notification
from notifications.utils import send_notification_email





def _display_name(user) -> str:
	"""通知文面用の表示名（ログインID/username は露出させない）。"""
	prof = getattr(user, "userprofile", None)
	nickname = (getattr(prof, "nickname", "") or "").strip() if prof else ""
	return nickname or "会員"


# 1) いいね！を受け取った通知
@receiver(post_save, sender=Match)
def notify_like(sender, instance, created, **kwargs):
	if not created or instance.status != "like":
		return

	Notification.objects.create(
		user=instance.to_user,
		target=instance,
		verb="like",
		text=f"{_display_name(instance.from_user)} さんから いいね！",
	)

	send_notification_email(
		user=instance.to_user,
		template="notify_like",
		context={
			"to_user":      instance.to_user,
			"from_user":    instance.from_user,
			"to_profile":   instance.to_user.userprofile,
			"from_profile": instance.from_user.userprofile,
			"now":          timezone.now(),
		},
	)


# 2) マッチ成立
@receiver(post_save, sender=Match)
def notify_match(sender, instance, created, **kwargs):
	if instance.status != "matched":
		return

	ct = ContentType.objects.get_for_model(Match)

	for u, other in (
		(instance.from_user, instance.to_user),
		(instance.to_user,   instance.from_user),
	):
		if Notification.objects.filter(
			user=u,
			content_type=ct,
			object_id=instance.id,
			verb="match",
		).exists():
			continue

		Notification.objects.create(
			user=u,
			content_type=ct,
			object_id=instance.id,
			verb="match",
			text=f"{_display_name(other)} さんとマッチしました！",
		)

		send_notification_email(
			user=u,
			template="notify_match",
			context={
				"to_user":      u,
				"from_user":    other,
				"to_profile":   u.userprofile,
				"from_profile": other.userprofile,
				"now":          timezone.now(),
			},
		)


# 3) 新着メッセージ
@receiver(post_save, sender=Message)
def notify_message(sender, instance, created, **kwargs):
	if not created:
		return

	Notification.objects.create(
		user=instance.receiver,
		target=instance,
		verb="message",
		text=f"{_display_name(instance.sender)} さんから新しいメッセージ",
	)

	send_notification_email(
		user=instance.receiver,
		template="notify_message",
		context={
			"to_user":      instance.receiver,
			"from_user":    instance.sender,
			"to_profile":   instance.receiver.userprofile,
			"from_profile": instance.sender.userprofile,
			"snippet":      "",
			"now":          timezone.now(),
		},
	)


# 4) 本人確認関連
@receiver(post_save, sender=UserProfile)
def notify_id_doc_events(sender, instance, **kwargs):
	# 書類アップロード
	if instance.tracker.has_changed("id_doc_image") and instance.id_doc_image:
		Notification.objects.create(
			user=instance.user,
			target=instance,
			verb="id_doc_uploaded",
			text="本人確認書類を受け取りました",
		)
		send_notification_email(
			user=instance.user,
			template="id_doc_uploaded",
			context={
				"user":    instance.user,
				"profile": instance,
				"now":     timezone.now(),
			},
		)

	# 注: 本人確認「完了」の通知は旧カラム id_doc_verified ではなく、
	# 正本である VerificationSubmission(identify) の承認時に
	# notify_verification_events（verb="verification_approved"）から送る。
	# 旧フラグ起点の通知は is_verified と食い違う誤通知になり得るため廃止。


@receiver(post_save, sender=VerificationSubmission)
def notify_verification_events(sender, instance, created, **kwargs):
	"""
	提出時・承認／差し戻し時の通知
	"""
	# 1) 書類提出（新規作成）
	if created:
		Notification.objects.create(
			user=instance.user,
			target=instance,
			verb="verification_uploaded",
			text=f"{instance.get_doc_type_display()} を提出しました",
		)
		send_notification_email(
			user=instance.user,
			template="verification_uploaded",
			context={
				"user": instance.user,
				"doc_type": instance.get_doc_type_display(),
				"now": timezone.now(),
			},
		)
		return

	# 2) ステータス変更（APPROVED / REJECTED）
	if instance.tracker.has_changed('status'):
		if instance.status == VerificationSubmission.Status.APPROVED:
			verb = "verification_approved"
			text = f"{instance.get_doc_type_display()} が承認されました"
			template = "verification_approved"
		elif instance.status == VerificationSubmission.Status.REJECTED:
			verb = "verification_rejected"
			text = f"{instance.get_doc_type_display()} が差し戻されました"
			template = "verification_rejected"
		else:
			return  # pending → pending 等は無視

		Notification.objects.create(
			user=instance.user,
			target=instance,
			verb=verb,
			text=text,
		)
		send_notification_email(
			user=instance.user,
			template=template,
			context={
				"user": instance.user,
				"doc_type": instance.get_doc_type_display(),
				"now": timezone.now(),
			},
		)






@receiver(post_save, sender=Report)
def handle_report(sender, instance, created, **kwargs):
    if not created:
        return
    transaction.on_commit(lambda: send_notification_email(
        user=instance.reporter,
        template="report_submitted",
        context={"user": instance.reporter, "now": timezone.now()},
    ))
    reviewers = get_user_model().objects.filter(is_superuser=True, is_active=True)
    Notification.objects.bulk_create([
        Notification(
            user=reviewer,
            content_type=ContentType.objects.get_for_model(Report),
            object_id=instance.pk,
            verb="new_report",
            text="新しい通報が届きました。管理画面で内容を確認してください。",
        )
        for reviewer in reviewers
    ])
