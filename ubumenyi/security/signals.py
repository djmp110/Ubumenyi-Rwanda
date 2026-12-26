from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver

from . import audit


@receiver(user_logged_in)
def record_login(sender, request, user, **kwargs):
    audit.log(request, "login", user=user)


@receiver(user_logged_out)
def record_logout(sender, request, user, **kwargs):
    if user:
        audit.log(request, "logout", user=user)


@receiver(user_login_failed)
def record_failed_login(sender, credentials, request=None, **kwargs):
    audit.log(request, "login_failed", credentials.get("username", ""))
