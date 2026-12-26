"""Helpers shared by the tests."""
from django.utils import timezone

PASSWORD = "a-long-test-pass-9"


def login_verified(client, user):
    """Log in as someone who has already passed two-step login (staff must have it)."""
    import pyotp

    from .models import TwoFactor

    TwoFactor.objects.get_or_create(
        user=user, defaults={"secret": pyotp.random_base32(), "confirmed_at": timezone.now()},
    )
    client.force_login(user)
    session = client.session
    session["two_factor_ok"] = user.pk
    session.save()
