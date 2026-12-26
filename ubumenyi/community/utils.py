from django.db.models import Q
from django.utils.http import url_has_allowed_host_and_scheme

from .models import Block, Notification


def safe_next(request, fallback):
    """Where to go after a form. Only addresses on this site are accepted."""
    target = request.POST.get("next", "")
    if target and url_has_allowed_host_and_scheme(
        target, allowed_hosts={request.get_host()}, require_https=request.is_secure(),
    ):
        return target
    return fallback


def is_blocked(one, other):
    """True if either of the two members has blocked the other."""
    return Block.objects.filter(
        Q(blocker=one, blocked=other) | Q(blocker=other, blocked=one)).exists()


def notify(recipient, actor, verb, story=None, topic=None):
    """Tell someone what happened, without repeating an unread notice."""
    if recipient == actor or is_blocked(recipient, actor):
        return
    Notification.objects.get_or_create(
        recipient=recipient, actor=actor, verb=verb, story=story, topic=topic, is_read=False,
    )
