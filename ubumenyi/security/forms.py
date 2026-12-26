from django import forms
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError

from culture.forms import SignUpForm

from .throttle import client_ip, login_blocked


class BlockedMessage:
    """Say plainly that the login is paused, not that the password is wrong."""

    def get_invalid_login_error(self):
        if login_blocked(self.data.get("username", ""), client_ip(self.request)):
            return ValidationError(
                "Too many failed tries. Wait 15 minutes and try again.", code="blocked")
        return super().get_invalid_login_error()


class LoginForm(BlockedMessage, AuthenticationForm):
    pass


class AdminLoginForm(BlockedMessage, AdminAuthenticationForm):
    pass


class MemberSignUpForm(SignUpForm):
    consent = forms.BooleanField(
        label="I have read the privacy notice and I agree",
        error_messages={"required": "Please accept the privacy notice to join."},
    )


class CodeForm(forms.Form):
    code = forms.CharField(
        max_length=20, label="Code",
        widget=forms.TextInput(attrs={"autocomplete": "one-time-code", "autofocus": True}),
    )


class PasswordForm(forms.Form):
    password = forms.CharField(
        label="Your password", strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )


class PasswordAndCodeForm(PasswordForm):
    code = forms.CharField(max_length=20, label="Code from your app, or a recovery code")


class ResendForm(forms.Form):
    email = forms.EmailField(label="The email you signed up with")
