"""Who may open each part of the admin portal."""
from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.urls import reverse, reverse_lazy

from .roles import role_key


LABELS = {"student": "Student", "teacher": "Teacher", "agent": "Agent",
          "shareholder": "Shareholder", "admin": "Content admin"}


def role_of(user):
    if user.is_superuser:
        return "Owner"
    return LABELS[role_key(user)]


def staff_page(permission=None, owner_only=False):
    """Staff only. With a permission, only staff whose role includes it."""
    def decorator(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path(), reverse("admin_login"))
            allowed = (
                request.user.is_staff
                and (not owner_only or request.user.is_superuser)
                and (not permission or request.user.has_perm(permission))
            )
            if not allowed:
                raise PermissionDenied
            return view(request, *args, **kwargs)
        # The login middleware runs first, so it must know where staff log in.
        wrapped.login_url = reverse_lazy("admin_login")
        return wrapped
    return decorator
