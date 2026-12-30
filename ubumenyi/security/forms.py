from django import forms
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError

from culture.forms import SignUpForm

from . import admin_code as codes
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
    role = forms.ChoiceField(
        label="I am joining as a", widget=forms.RadioSelect,
        choices=[
            ("student", "Student: learn, comment and like"),
            ("teacher", "Teacher: add lessons, content and live sessions"),
            ("agent", "Agent: invite people, add stories, pictures and events"),
            ("shareholder", "Shareholder: see site numbers, take reports, send ideas"),
            ("admin", "Admin: check and publish content, see members (needs the admin code)"),
        ],
        help_text="Teacher, agent and shareholder start after the site owner approves them.",
        error_messages={"required": "Choose who you are joining as."},
    )
    admin_code = forms.CharField(
        label="Admin code", required=False, strip=True, max_length=200,
        widget=forms.PasswordInput(attrs={"autocomplete": "off"}),
        help_text="Only for Admin. Leave it empty for every other role.",
    )
    consent = forms.BooleanField(
        label="I have read the privacy notice and I agree",
        error_messages={"required": "Please accept the privacy notice to join."},
    )

    def __init__(self, *args, request=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.request = request
        # The code belongs right under the role it is for.
        self.order_fields(["username", "email", "password1", "password2", "role",
                           "admin_code", "consent"])

    def clean(self):
        data = super().clean()
        if data.get("role") == "admin":
            problem = codes.refusal(self.request, data.get("admin_code", ""))
            if problem:
                self.add_error("admin_code", problem)
        return data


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
