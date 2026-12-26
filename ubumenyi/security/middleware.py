import time
from urllib.parse import quote

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout
from django.shortcuts import redirect
from django.urls import reverse

from .twofactor import device_for


class AccountProtectionMiddleware:
    """Checks made on every request, whatever page it is for.

    * A member with two-step login sees nothing until the code is entered.
    * Staff must set up two-step login before doing anything.
    * Staff are logged out after half an hour without activity.
    * Pages for signed-in people are never stored by the browser.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            stop = self.check_idle(request) or self.check_two_factor(request)
            if stop:
                return stop
        response = self.get_response(request)
        response.headers.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=()")
        if request.user.is_authenticated and not response.has_header("Cache-Control"):
            response["Cache-Control"] = "private, no-store"
        return response

    def check_idle(self, request):
        if not request.user.is_staff:
            return None
        now = time.time()
        last = request.session.get("last_seen")
        if last and now - last > settings.STAFF_IDLE_SECONDS:
            logout(request)
            messages.info(request, "You were logged out because nothing happened for a while.")
            return redirect("login")
        request.session["last_seen"] = now
        return None

    def check_two_factor(self, request):
        path = request.path
        public = ("/" + settings.STATIC_URL.lstrip("/"), "/" + settings.MEDIA_URL.lstrip("/"),
                  "/sw.js", "/manifest.webmanifest")
        if path.startswith(public):
            return None
        if request.session.get("two_factor_ok") == request.user.pk:
            return None
        if device_for(request.user):
            step = reverse("two_factor_verify")
        elif request.user.is_staff:
            step = reverse("two_factor_setup")
        else:
            return None
        request.two_factor_pending = True
        if path in (step, reverse("logout"), reverse("admin:logout"), reverse("privacy")):
            return None
        return redirect(f"{step}?next={quote(request.get_full_path(), safe='/')}")
