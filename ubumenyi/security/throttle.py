"""Counting tries, so passwords cannot be guessed and nobody can flood the site."""
from datetime import timedelta
from ipaddress import ip_address

from django.conf import settings
from django.utils import timezone

from .models import Attempt

LOGIN_WINDOW = 15 * 60


def client_ip(request):
    if request is None:
        return ""
    if settings.CLIENT_IP_HEADER:
        try:
            return str(ip_address(request.META.get(settings.CLIENT_IP_HEADER, "").strip()))
        except ValueError:
            pass  # missing or not an address
    proxies = settings.TRUSTED_PROXIES
    if proxies:
        chain = [p.strip() for p in request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")
                 if p.strip()]
        if len(chain) >= proxies:
            return chain[-proxies]
    return request.META.get("REMOTE_ADDR", "")


def recent(kind, key, seconds):
    since = timezone.now() - timedelta(seconds=seconds)
    return Attempt.objects.filter(kind=kind, key=key[:200], created_at__gte=since)


def record(kind, key):
    Attempt.objects.filter(created_at__lt=timezone.now() - timedelta(days=2)).delete()
    return Attempt.objects.create(kind=kind, key=key[:200])


def clear(kind, key):
    Attempt.objects.filter(kind=kind, key=key[:200]).delete()


def allow(kind, key, limit, seconds):
    """Count one try. False when there have already been too many."""
    if recent(kind, key, seconds).count() >= limit:
        return False
    record(kind, key)
    return True


def login_keys(username, ip):
    """(kind, key, how many wrong tries are allowed in fifteen minutes)."""
    name = (username or "").casefold()
    return [
        ("login_pair", f"{name}|{ip}", 5),   # one name from one address
        ("login_ip", ip, 20),                # one address trying many names
        ("login_name", name, 50),            # many addresses trying one name
    ]


def login_blocked(username, ip):
    return any(recent(kind, key, LOGIN_WINDOW).count() >= limit
               for kind, key, limit in login_keys(username, ip))
