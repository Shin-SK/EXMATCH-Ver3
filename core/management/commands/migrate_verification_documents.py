from collections import Counter

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Q

from core.models import ProfilePhoto, UserProfile, VerificationDocument, VerificationSubmission
from core.verification_images import normalize_verification_image


class Command(BaseCommand):
    help = "Inventory, copy, or remove verified copies of legacy verification media."

    def add_arguments(self, parser):
        mode = parser.add_mutually_exclusive_group()
        mode.add_argument("--copy", action="store_true", help="Copy active members' legacy files into private storage.")
        mode.add_argument("--purge", action="store_true", help="Remove sources only after their private copy has been verified.")

    def handle(self, *args, **options):
        submissions = VerificationSubmission.objects.exclude(image="").exclude(image__isnull=True)
        profiles = UserProfile.objects.exclude(id_doc_image="").exclude(id_doc_image__isnull=True)
        if not options["copy"] and not options["purge"]:
            self.stdout.write(f"Legacy submissions: {submissions.count()}; legacy identity fields: {profiles.count()}.")
            return

        counts = Counter()
        sources = (
            (VerificationSubmission, submissions, "image"),
            (UserProfile, profiles, "id_doc_image"),
        )
        for model, queryset, field_name in sources:
            for pk in queryset.values_list("pk", flat=True).iterator():
                try:
                    result = self.process_source(model, pk, field_name, purge=options["purge"])
                    counts[result] += 1
                except Exception as exc:
                    counts["error"] += 1
                    self.stderr.write(f"{model.__name__} #{pk}: {type(exc).__name__}")
        self.stdout.write(", ".join(f"{key}: {value}" for key, value in sorted(counts.items())) or "No legacy files.")
        if any(counts[key] for key in ("error", "mismatch", "retired", "shared")):
            raise CommandError("Some legacy files need manual resolution. Their references were kept.")

    @transaction.atomic
    def process_source(self, model, pk, field_name, *, purge):
        user_id = model.objects.values_list("user_id", flat=True).get(pk=pk)
        get_user_model().objects.select_for_update().get(pk=user_id)
        obj = model.objects.select_for_update().select_related("user").get(pk=pk)
        legacy = getattr(obj, field_name)
        if not legacy:
            return "unchanged"
        if not obj.user.is_active or (model is UserProfile and obj.deleted_at):
            return "retired"

        submission = obj if model is VerificationSubmission else VerificationSubmission.objects.filter(
            user=obj.user, doc_type=VerificationSubmission.DocType.IDENTIFY,
        ).first()
        document = VerificationDocument.objects.filter(submission=submission).first() if submission else None
        if purge and not document:
            return "mismatch"

        if not legacy.storage.exists(legacy.name):
            return "error"

        with legacy.storage.open(legacy.name, "rb") as source:
            image = normalize_verification_image(source)

        if document and bytes(document.image) != image:
            return "mismatch"
        if purge:
            submissions = VerificationSubmission.objects.filter(image=legacy.name)
            profiles = UserProfile.objects.filter(id_doc_image=legacy.name)
            if model is VerificationSubmission:
                submissions = submissions.exclude(pk=pk)
            else:
                profiles = profiles.exclude(pk=pk)
            used_by_profile = UserProfile.objects.filter(
                Q(profile_image=legacy.name) | Q(lciq_image=legacy.name)
            ).exists()
            # The same member can have an identity submission and an old profile
            # field pointing to the very same file.
            same_submission = submissions.filter(
                pk=submission.pk, doc_type=VerificationSubmission.DocType.IDENTIFY,
            )
            same_profile = profiles.filter(user_id=user_id, deleted_at__isnull=True)
            if submission.doc_type != VerificationSubmission.DocType.IDENTIFY:
                same_profile = profiles.none()
            if (
                submissions.exclude(pk__in=same_submission.values("pk")).exists()
                or profiles.exclude(pk__in=same_profile.values("pk")).exists()
                or used_by_profile
                or ProfilePhoto.objects.filter(image=legacy.name).exists()
            ):
                return "shared"
            deleted = legacy.storage.delete(legacy.name)
            if deleted is False or legacy.storage.exists(legacy.name):
                return "error"
            same_submission.update(image="")
            same_profile.update(id_doc_image="")
            model.objects.filter(pk=pk).update(**{field_name: ""})
            return "purged"

        if document:
            return "already-copied"
        if submission is None:
            submission = VerificationSubmission.objects.bulk_create([
                VerificationSubmission(
                    user=obj.user, doc_type=VerificationSubmission.DocType.IDENTIFY,
                    status=(VerificationSubmission.Status.APPROVED
                            if obj.id_doc_verified else VerificationSubmission.Status.PENDING),
                ),
            ])[0]
        VerificationDocument.objects.create(submission=submission, image=image)
        return "copied"
