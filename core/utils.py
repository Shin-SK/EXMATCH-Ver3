# core/utils.py
import logging
import math
import os
import re
import unicodedata

import requests
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Case, Count, IntegerField, Prefetch, Q, Value, When

from .models import (
    Block,
    Match,
    ProfileField,
    ProfileFieldValue,
    UserProfile,
    VerificationSubmission,
)

logger = logging.getLogger(__name__)


def get_matched_users(user):
    """
    ログインユーザーと 'matched' 状態の相手ユーザーをリストで返す
    """
    records = Match.objects.filter(
        Q(from_user=user, status='matched') |
        Q(to_user=user,   status='matched')
    ).select_related('from_user', 'to_user').order_by('-created_at')

    seen, users = set(), []
    for m in records:
        partner = m.to_user if m.from_user == user else m.from_user
        if partner.id not in seen:
            users.append(partner)
            seen.add(partner.id)
    return users


def geocode_address(address):
    api_key = os.getenv("GOOGLE_MAPS_API_KEY", "")
    if not address or not api_key:
        return None, None
    try:
        response = requests.get(
            "https://maps.googleapis.com/maps/api/geocode/json",
            params={"address": address, "key": api_key},
            timeout=4,
        )
        response.raise_for_status()
        data = response.json()
        if data.get("status") == "OK" and data.get("results"):
            location = data["results"][0]["geometry"]["location"]
            return location["lat"], location["lng"]
    except requests.HTTPError as exc:
        status = getattr(getattr(exc, "response", None), "status_code", "unknown")
        logger.warning("geocode_address failed (HTTP %s)", status)
    except (requests.RequestException, KeyError, ValueError) as exc:
        logger.warning("geocode_address failed (%s)", exc.__class__.__name__)
    return None, None


def haversine_distance(lat1, lon1, lat2, lon2):
    R = 6371.0  # 地球の半径(km)
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (math.sin(d_lat/2) ** 2
         + math.cos(math.radians(lat1))
         * math.cos(math.radians(lat2))
         * math.sin(d_lon/2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    distance = R * c
    return distance


def unverified(user):
    """ログイン済み & LCIQ入力済みなら False → ぼかさない"""
    return (not user.is_authenticated) or not getattr(user.userprofile, "lciq", "")




def attach_normal_pfv(user_qs):
    normal_pfv = Prefetch(
        "userprofile__profilefieldvalue_set",
        queryset=ProfileFieldValue.objects
                 .select_related("field")
                 .filter(field__category="normal"),
        to_attr="normal_pfvs"
    )
    return user_qs.prefetch_related(normal_pfv)


#誹謗中傷ワード系

# ひらがな⇔カタカナ変換用
_kana_table = str.maketrans(
    "ぁあぃいぅうぇえぉおゃやゅゆょよっゎわゐゑゕゖゔ",
    "ァアィイゥウェエォオャヤュユョヨッヮワヰヱヵヶヴ"
)

def _normalize(text: str) -> str:
    # 半角→全角・大文字小文字統一など
    text = unicodedata.normalize('NFKC', text)
    # カタカナをひらがなに寄せる（or 逆でも可）
    text = text.translate(_kana_table)
    return text.lower()

NG_PATTERNS = [re.compile(re.escape(_normalize(w))) for w in settings.NG_WORDS]

def contains_ng(text: str) -> bool:
    norm = _normalize(text)
    return any(p.search(norm) for p in NG_PATTERNS)




def order_by_quality(user_ids):
    profiles = (
        UserProfile.objects
        .filter(user_id__in=user_ids)
        .annotate(
            has_lciq=Case(
                When(lciq_image__isnull=False, then=Value(1)),
                default=Value(0), output_field=IntegerField()),
            verified_docs=Count(
                'user__verifications__doc_type',
                filter=Q(user__verifications__status=
                         VerificationSubmission.Status.APPROVED),
                distinct=True)
        )
        .order_by('-has_lciq', '-verified_docs', '-user__last_login')
    )
    ordered_ids = list(profiles.values_list('user_id', flat=True))
    when = [When(id=pk, then=pos) for pos, pk in enumerate(ordered_ids)]
    return attach_normal_pfv(
        get_user_model().objects
        .filter(id__in=ordered_ids)
        .annotate(_o=Case(*when, output_field=IntegerField()))
        .order_by('_o')
    )


def conversation_is_blocked(user, other):
    return Block.objects.filter(
        Q(blocker=user, blocked=other) | Q(blocker=other, blocked=user)
    ).exists()


def message_send_denial(user, other):
    if user.pk == other.pk:
        return "SELF_MESSAGE"
    if conversation_is_blocked(user, other):
        return "BLOCKED"
    if user.is_staff:
        return None
    if not Match.objects.filter(
        Q(from_user=user, to_user=other) | Q(from_user=other, to_user=user),
        status="matched",
    ).exists():
        return "MATCH_REQUIRED"
    if not user.userprofile.is_verified:
        return "IDENTITY_REQUIRED"
    if not user.userprofile.can_send_message_to(other):
        return "FIRST_MESSAGE_ONLY"
    return None


def lock_members(*member_ids):
    return {
        member.pk: member
        for member in get_user_model()._base_manager.select_for_update()
        .filter(pk__in=member_ids, is_active=True).order_by("pk")
    }


@transaction.atomic
def toggle_member_block(blocker_id, target_id):
    members = lock_members(blocker_id, target_id)
    if blocker_id not in members or target_id not in members:
        raise get_user_model().DoesNotExist
    block = Block.objects.filter(blocker_id=blocker_id, blocked_id=target_id).first()
    if block:
        block.delete()
        return False
    Block.objects.create(blocker_id=blocker_id, blocked_id=target_id)
    return True


@transaction.atomic
def register_like(sender, receiver):
    members = lock_members(sender.pk, receiver.pk)
    if sender.pk == receiver.pk or len(members) != 2 or conversation_is_blocked(sender, receiver):
        return None

    forward, _ = Match.objects.get_or_create(from_user=sender, to_user=receiver)
    if forward.status == "unmatched":
        forward.status = "like"
        forward.save(update_fields=["status"])
    reverse = Match.objects.filter(from_user=receiver, to_user=sender).first()
    if not reverse or reverse.status == "unmatched":
        return False
    if forward.status != "matched" or reverse.status != "matched":
        Match.objects.filter(pk__in=[forward.pk, reverse.pk]).update(status="matched")
        forward.status = "matched"
        forward.save(update_fields=["status"])
    return True


def can_view_plus_profile(viewer, target):
    if (
        viewer.user_id == target.user_id
        or not target.share_plus_profile
        or not viewer.has_option
        or not viewer.is_verified
        or not target.is_verified
        or conversation_is_blocked(viewer.user, target.user)
    ):
        return False
    return Match.objects.filter(
        Q(from_user_id=viewer.user_id, to_user_id=target.user_id)
        | Q(from_user_id=target.user_id, to_user_id=viewer.user_id),
        status="matched",
    ).exists()
