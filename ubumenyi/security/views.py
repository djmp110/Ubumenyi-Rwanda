import json

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_not_required, login_required
from django.contrib.auth.models import User
from django.core.serializers.json import DjangoJSONEncoder
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

import pyotp

from portal.models import Membership
from portal.roles import set_role

from . import audit, mail, privacy, throttle, twofactor
from .forms import (
    AdminLoginForm, CodeForm, LoginForm, MemberSignUpForm, PasswordAndCodeForm, PasswordForm,
    ResendForm,
)
from .models import AuditEvent, Consent, EmailVerification, TwoFactor

PRIVACY_VERSION = "2026-12"


def too_many(request):
    return render(request, "security/too_many.html", status=429)


# Signing up and logging in

class LoginView(auth_views.LoginView):
    template_name = "culture/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def get_default_redirect_url(self):
        """Users go to the user portal, teachers and administrators to theirs."""
        return reverse("manage_home" if self.request.user.is_staff else "dashboard")


class AdminLoginView(LoginView):
    template_name = "portal/admin_login.html"
    authentication_form = AdminLoginForm
    redirect_authenticated_user = False


def _inviting_agent(code):
    """Whose link brought this person, if it was an agent's."""
    if not code:
        return None
    agent = Membership.objects.filter(
        invite_code=code[:16], role="agent", user__is_active=True).first()
    return agent.user if agent else None


@login_not_required
def signup(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = MemberSignUpForm(request.POST or None, request=request)
    if request.method == "POST" and form.is_valid():
        if not throttle.allow("signup", throttle.client_ip(request), 10, 3600):
            return too_many(request)
        mail.remove_unconfirmed()
        email = form.cleaned_data["email"]
        # The same answer either way, so nobody can find out who is a member.
        if User.objects.filter(email__iexact=email).exists():
            mail.send_already_registered(request, email)
        else:
            user = form.save(commit=False)
            user.is_active = False
            user.save()
            EmailVerification.objects.create(user=user)
            Consent.objects.create(user=user, version=PRIVACY_VERSION)
            role = form.cleaned_data["role"]
            # The admin code was checked by the form. Any other powerful role is only
            # a wish here: the owner decides.
            Membership.objects.create(
                user=user, wanted="" if role in ("student", "admin") else role,
                invited_by=_inviting_agent(request.GET.get("agent", "")))
            if role == "admin":
                set_role(user, "admin")
                audit.log(request, "admin_made_with_code", user.username)
            mail.send_verification(request, user)
            audit.log(request, "account_created", user.username)
        return redirect("signup_done")
    return render(request, "culture/signup.html", {"form": form})


@login_not_required
def signup_done(request):
    return render(request, "security/signup_done.html")


@login_not_required
def verify_email(request, token):
    user = mail.pending_user(token)
    if request.method == "POST" and user:
        user.is_active = True
        user.save(update_fields=["is_active"])
        EmailVerification.objects.filter(user=user).delete()
        audit.log(request, "email_confirmed", user.username)
        messages.success(request, "Your email is confirmed. You can log in now.")
        return redirect("login")
    return render(request, "security/verify_email.html", {"valid": user is not None})


@login_not_required
def resend_verification(request):
    form = ResendForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if not throttle.allow("resend", throttle.client_ip(request), 3, 3600):
            return too_many(request)
        user = User.objects.filter(
            email__iexact=form.cleaned_data["email"], is_active=False,
            pending_email__isnull=False,
        ).first()
        if user:
            mail.send_verification(request, user)
        return redirect("signup_done")
    return render(request, "security/resend.html", {"form": form})


# Passwords

class PasswordChangeView(auth_views.PasswordChangeView):
    template_name = "culture/password_change.html"
    success_url = reverse_lazy("account")

    def post(self, request, *args, **kwargs):
        # A stolen session must not be a way to guess the password.
        if not throttle.allow("reauth", str(request.user.pk), 5, 900):
            return too_many(request)
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        throttle.clear("reauth", str(self.request.user.pk))
        response = super().form_valid(form)
        audit.log(self.request, "password_changed")
        mail.notify_account_change(self.request.user, "the password was changed")
        messages.success(self.request, "Your password was changed.")
        return response


class PasswordResetView(auth_views.PasswordResetView):
    template_name = "culture/password_reset_form.html"

    def form_valid(self, form):
        if not throttle.allow("password_reset", throttle.client_ip(self.request), 5, 3600):
            return too_many(self.request)
        audit.log(self.request, "password_reset_asked")
        return super().form_valid(form)


class PasswordResetConfirmView(auth_views.PasswordResetConfirmView):
    template_name = "culture/password_reset_confirm.html"

    def form_valid(self, form):
        response = super().form_valid(form)
        audit.log(self.request, "password_reset_done", self.user.username)
        mail.notify_account_change(self.user, "the password was changed")
        return response


# Two-step login

def _next_page(request):
    target = request.GET.get("next", "")
    if url_has_allowed_host_and_scheme(
            target, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return target
    return "/"


def password_ok(request, password):
    """Ask for the password again before a sensitive change, with a limit."""
    key = str(request.user.pk)
    if not throttle.allow("reauth", key, 5, 900):
        messages.error(request, "Too many tries. Wait 15 minutes.")
        return False
    if not request.user.check_password(password):
        messages.error(request, "That password is not right.")
        return False
    throttle.clear("reauth", key)
    return True


def _code_ok(request, device, code):
    key = str(request.user.pk)
    if not throttle.allow("two_factor", key, 5, 900):
        messages.error(request, "Too many wrong codes. Wait 15 minutes.")
        return False
    if twofactor.verify_code(device, code):
        ok = True
    else:
        ok = twofactor.use_recovery_code(device, code)
        if ok:
            audit.log(request, "recovery_code_used")
    if ok:
        throttle.clear("two_factor", key)
    else:
        audit.log(request, "two_factor_failed")
        messages.error(request, "That code is not right, or it was already used.")
    return ok


@login_required
def two_factor_verify(request):
    device = twofactor.device_for(request.user)
    if not device or request.session.get("two_factor_ok") == request.user.pk:
        return redirect(_next_page(request))
    form = CodeForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if _code_ok(request, device, form.cleaned_data["code"]):
            request.session["two_factor_ok"] = request.user.pk
            return redirect(_next_page(request))
    return render(request, "security/two_factor_verify.html", {"form": form})


@login_required
def two_factor_setup(request):
    device, _ = TwoFactor.objects.get_or_create(
        user=request.user, defaults={"secret": pyotp.random_base32()})
    if device.confirmed_at:
        return redirect("account")
    form = PasswordAndCodeForm(request.POST or None)
    form.fields["code"].label = "The six numbers your app shows now"
    if request.method == "POST" and form.is_valid():
        if password_ok(request, form.cleaned_data["password"]) and \
                _code_ok(request, device, form.cleaned_data["code"]):
            device.refresh_from_db()
            device.confirmed_at = timezone.now()
            device.save(update_fields=["confirmed_at"])
            codes = twofactor.make_recovery_codes(device)
            request.session["two_factor_ok"] = request.user.pk
            request.two_factor_pending = False
            audit.log(request, "two_factor_on")
            mail.notify_account_change(request.user, "two-step login was turned on")
            return render(request, "security/recovery_codes.html", {
                "recovery_codes": codes, "next": _next_page(request)})
    return render(request, "security/two_factor_setup.html", {
        "form": form, "qr": twofactor.qr_svg(request.user, device.secret),
        "secret": device.secret,
    })


@login_required
def two_factor_disable(request):
    device = twofactor.device_for(request.user)
    if not device:
        return redirect("account")
    form = PasswordAndCodeForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if password_ok(request, form.cleaned_data["password"]) and \
                _code_ok(request, device, form.cleaned_data["code"]):
            device.delete()
            audit.log(request, "two_factor_off")
            mail.notify_account_change(request.user, "two-step login was turned off")
            messages.success(request, "Two-step login is off.")
            return redirect("account")
    return render(request, "security/confirm.html", {
        "form": form, "title": "Turn off two-step login",
        "warning": "Your account will be protected by your password only.",
        "button": "Turn it off",
    })


@login_required
def recovery_codes(request):
    device = twofactor.device_for(request.user)
    if not device:
        return redirect("account")
    form = PasswordForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if password_ok(request, form.cleaned_data["password"]):
            codes = twofactor.make_recovery_codes(device)
            audit.log(request, "recovery_codes_renewed")
            return render(request, "security/recovery_codes.html", {
                "recovery_codes": codes, "next": "/account/"})
    return render(request, "security/confirm.html", {
        "form": form, "title": "Make new recovery codes",
        "warning": "The old codes will stop working.", "button": "Make new codes",
    })


# My account and my data

@login_required
def account(request):
    return render(request, "security/account.html", {
        "two_factor": twofactor.device_for(request.user),
        "events": AuditEvent.objects.filter(actor=request.user)[:10],
    })


@login_required
def export_data(request):
    form = PasswordForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if password_ok(request, form.cleaned_data["password"]):
            audit.log(request, "data_downloaded")
            text = json.dumps(privacy.export(request.user), cls=DjangoJSONEncoder,
                              indent=2, ensure_ascii=False)
            response = HttpResponse(text, content_type="application/json; charset=utf-8")
            response["Content-Disposition"] = 'attachment; filename="my-ubumenyi-data.json"'
            return response
    return render(request, "security/confirm.html", {
        "form": form, "title": "Download my data",
        "warning": "You get one file with what this site holds about you. Keep it private.",
        "button": "Download",
    })


@login_required
def delete_account(request):
    if request.user.is_staff:
        messages.error(request, "A staff account can only be removed by the site owner.")
        return redirect("account")
    form = PasswordForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if password_ok(request, form.cleaned_data["password"]):
            audit.log(request, "account_deleted", request.user.username)
            user = request.user
            logout(request)
            privacy.delete_account(user)
            messages.success(request, "Your account and your data were deleted.")
            return redirect("home")
    return render(request, "security/confirm.html", {
        "form": form, "title": "Delete my account",
        "warning": "Your profile, stories, comments, messages, notes, results and "
                   "certificates are deleted. This cannot be undone.",
        "button": "Delete my account for ever",
    })


@login_not_required
def privacy_notice(request):
    return render(request, "security/privacy.html", {"version": PRIVACY_VERSION})
