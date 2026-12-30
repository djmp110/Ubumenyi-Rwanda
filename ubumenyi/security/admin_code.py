"""The secret admin code: besides the owner's own page, the only way to an admin account.

The code is set on the server (ADMIN_CODE) and is never written in the project.
"""
from django.conf import settings
from django.core.checks import Warning, register
from django.utils.crypto import constant_time_compare

from . import audit, throttle

SHORTEST = 12  # a shorter code is too easy to guess, so it does not work at all
TRIES, HOUR = 5, 60 * 60  # wrong codes from one address
ALL_TRIES, DAY = 50, 24 * HOUR  # wrong codes from everyone together


def expected():
    code = settings.ADMIN_CODE.strip()
    return code if len(code) >= SHORTEST else ""


def refusal(request, typed):
    """None when the code is right, otherwise the words to show."""
    address = throttle.client_ip(request)
    if (throttle.recent("admin_code", address, HOUR).count() >= TRIES
            or throttle.recent("admin_code_all", "all", DAY).count() >= ALL_TRIES):
        return "Too many wrong codes. Wait and try again later."
    code = expected()
    if code and constant_time_compare(typed.strip(), code):
        return None
    throttle.record("admin_code", address)
    throttle.record("admin_code_all", "all")
    audit.log(request, "admin_code_refused")
    return "The admin code is not right. Ask the person who holds it."


@register()
def check_admin_code(app_configs, **kwargs):
    if settings.ADMIN_CODE.strip() and not expected():
        return [Warning(
            f"ADMIN_CODE is shorter than {SHORTEST} characters, so it does not work.",
            id="security.W001")]
    return []
