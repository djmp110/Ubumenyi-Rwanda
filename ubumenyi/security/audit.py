import ipaddress
import logging

from .models import AuditEvent
from .throttle import client_ip

logger = logging.getLogger("security")


def log(request, action, target="", user=None):
    actor = user or getattr(request, "user", None)
    if actor is not None and not actor.is_authenticated:
        actor = None
    try:
        ip = str(ipaddress.ip_address(client_ip(request)))
    except ValueError:
        ip = None
    name = actor.get_username() if actor else ""
    AuditEvent.objects.create(
        actor=actor if actor and actor.pk else None, actor_name=name,
        action=action, target=str(target)[:200], ip=ip,
    )
    logger.info("%s user=%s target=%s ip=%s", action, name or "-", target or "-", ip or "-")
