from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied

from . import audit
from .models import Attempt
from .throttle import LOGIN_WINDOW, client_ip, login_keys, recent, record


class ProtectedBackend(ModelBackend):
    """The normal password check, with a limit on wrong tries.

    Every way of logging in (the site and the admin) goes through here.
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        username = username or kwargs.get(User.USERNAME_FIELD)
        if username is None or password is None:
            return None
        keys = login_keys(username, client_ip(request))
        # Count first and check second, so many requests at once cannot slip through.
        tries = [record(kind, key).pk for kind, key, _ in keys]
        counts = [(recent(kind, key, LOGIN_WINDOW).count(), limit) for kind, key, limit in keys]
        if any(count > limit for count, limit in counts):
            Attempt.objects.filter(pk__in=tries).delete()  # do not make the wait longer
            raise PermissionDenied
        user = super().authenticate(request, username=username, password=password)
        if user:
            Attempt.objects.filter(pk__in=tries).delete()
            Attempt.objects.filter(kind="login_pair", key=keys[0][1]).delete()
        elif counts[0][0] == counts[0][1]:
            audit.log(request, "login_locked", username)
        return user
