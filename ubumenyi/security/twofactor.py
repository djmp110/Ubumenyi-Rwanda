"""Two-step login: six-digit codes from an authenticator app, and recovery codes."""
import hmac
import io
import secrets
import time

import pyotp
import segno
from django.db import transaction
from django.utils.crypto import salted_hmac

from .models import TwoFactor

STEP = 30


def device_for(user):
    """The confirmed two-step login of a member, or None."""
    return TwoFactor.objects.filter(user=user, confirmed_at__isnull=False).first()


def qr_svg(user, secret):
    address = pyotp.TOTP(secret).provisioning_uri(name=user.username, issuer_name="Ubumenyi")
    buffer = io.BytesIO()
    segno.make(address, micro=False).save(
        buffer, kind="svg", xmldecl=False, svgns=False, scale=5, light="#ffffff")
    return buffer.getvalue().decode()


def verify_code(device, code):
    """Accept the code of this half minute (or the one before or after), once only."""
    code = code.replace(" ", "")
    if not (code.isascii() and code.isdigit() and len(code) == 6):
        return False
    totp = pyotp.TOTP(device.secret)
    now = int(time.time()) // STEP
    for step in (now - 1, now, now + 1):
        if hmac.compare_digest(totp.at(step * STEP), code):
            # Only succeeds if no code from this step or later has been used.
            used = TwoFactor.objects.filter(pk=device.pk, last_step__lt=step).update(last_step=step)
            return used == 1
    return False


def _hash(code):
    return salted_hmac("security.recovery", code, algorithm="sha256").hexdigest()


def make_recovery_codes(device, number=8):
    codes = [f"{secrets.token_hex(3)}-{secrets.token_hex(3)}" for _ in range(number)]
    device.recovery_hashes = [_hash(code) for code in codes]
    device.save(update_fields=["recovery_hashes"])
    return codes


@transaction.atomic
def use_recovery_code(device, code):
    device = TwoFactor.objects.select_for_update().get(pk=device.pk)
    hashed = _hash(code.strip().lower())
    if hashed not in device.recovery_hashes:
        return False
    device.recovery_hashes.remove(hashed)
    device.save(update_fields=["recovery_hashes"])
    return True
