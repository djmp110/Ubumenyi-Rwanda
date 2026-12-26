"""Emails that keep a member informed about their account."""
import logging
from datetime import timedelta

from django.contrib.auth.models import User
from django.core import signing
from django.core.mail import send_mail
from django.urls import reverse
from django.utils import timezone

from .models import EmailVerification

SALT = "security.verify-email"
LINK_HOURS = 48


def _send(to, subject, text):
    # A mail server that is down must not break the page.
    try:
        send_mail(f"Ubumenyi: {subject}", text, None, [to])
    except Exception:
        logging.getLogger("security").exception("An email could not be sent: %s", subject)


def send_verification(request, user):
    token = signing.dumps({"u": user.pk, "e": user.email}, salt=SALT)
    link = request.build_absolute_uri(reverse("verify_email", args=[token]))
    _send(user.email, "confirm your email",
          f"Hello {user.username},\n\nOpen this link to finish creating your account:\n{link}\n\n"
          f"It works for {LINK_HOURS} hours. If you did not sign up, ignore this email.\n")


def pending_user(token):
    """The account a confirmation link is for, only while it still waits."""
    try:
        data = signing.loads(token, salt=SALT, max_age=LINK_HOURS * 3600)
    except signing.BadSignature:
        return None
    return User.objects.filter(
        pk=data["u"], email=data["e"], is_active=False, pending_email__isnull=False).first()


def send_already_registered(request, email):
    link = request.build_absolute_uri(reverse("password_reset"))
    _send(email, "you already have an account",
          "Someone tried to create an account with this email address, but you already have one."
          f"\n\nIf you forgot your password, choose a new one here:\n{link}\n")


def notify_account_change(user, what):
    if user.email:
        _send(user.email, what,
              f"Hello {user.username},\n\n{what.capitalize()} on your account. If this was not "
              "you, change your password at once and tell the site administrator.\n")


def remove_unconfirmed():
    """Delete sign-ups never confirmed, so nobody can hold a name hostage."""
    old = timezone.now() - timedelta(hours=LINK_HOURS)
    ids = EmailVerification.objects.filter(
        created_at__lt=old, user__is_active=False, user__last_login__isnull=True,
    ).values_list("user_id", flat=True)
    User.objects.filter(pk__in=list(ids)).delete()
