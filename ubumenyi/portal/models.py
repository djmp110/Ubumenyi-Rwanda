import secrets

from django.contrib.auth.models import User
from django.db import models


class Membership(models.Model):
    """The role a person chose.

    Teachers and admins are staff: their power comes from their group, which only the
    owner gives. Here we keep the choice, and what is still waiting for the owner.
    """

    ROLES = [
        ("student", "Student"),
        ("teacher", "Teacher"),
        ("agent", "Agent"),
        ("shareholder", "Shareholder"),
        ("admin", "Admin"),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="membership")
    role = models.CharField(max_length=12, choices=ROLES, default="student")
    wanted = models.CharField(
        "asks to be", max_length=12, choices=ROLES, blank=True,
        help_text="Waiting for the owner to agree.")
    invite_code = models.CharField(max_length=16, unique=True, null=True, blank=True)
    invited_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="invited")

    def __str__(self):
        return f"{self.user.username}: {self.get_role_display()}"

    def invite(self):
        """An agent's own code, made the first time it is needed."""
        if not self.invite_code:
            self.invite_code = secrets.token_urlsafe(8)
            self.save(update_fields=["invite_code"])
        return self.invite_code


class Suggestion(models.Model):
    """An idea a shareholder sends to the admins."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="suggestions")
    text = models.TextField(max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]

    def __str__(self):
        return self.text[:60]
