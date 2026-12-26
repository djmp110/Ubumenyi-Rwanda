from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class Attempt(models.Model):
    """One counted try (a login, a code, a post). Used to slow down attackers."""

    kind = models.CharField(max_length=30)
    key = models.CharField(max_length=200)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        indexes = [models.Index(fields=["kind", "key", "created_at"])]

    def __str__(self):
        return f"{self.kind}: {self.key}"


class AuditEvent(models.Model):
    """A record of important actions. Nobody can edit it in the admin."""

    actor = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    actor_name = models.CharField(max_length=150, blank=True)
    action = models.CharField(max_length=40)
    target = models.CharField(max_length=200, blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        verbose_name = "activity record"

    def __str__(self):
        return f"{self.action} {self.actor_name}".strip()

    @property
    def label(self):
        return self.action.replace("_", " ").capitalize()


class EmailVerification(models.Model):
    """Exists only while a new account has not yet confirmed its email."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="pending_email")
    created_at = models.DateTimeField(auto_now_add=True)


class TwoFactor(models.Model):
    """Two-step login with an authenticator app."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="two_factor")
    secret = models.CharField(max_length=64)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    last_step = models.BigIntegerField(default=0, help_text="Stops a code being used twice.")
    recovery_hashes = models.JSONField(default=list, blank=True)

    class Meta:
        verbose_name = "two-step login"

    def __str__(self):
        return f"Two-step login of {self.user.username}"


class Consent(models.Model):
    """When a member accepted the privacy notice."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="consent")
    version = models.CharField(max_length=20)
    accepted_at = models.DateTimeField(auto_now_add=True)
