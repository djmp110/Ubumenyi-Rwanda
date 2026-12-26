"""A limit on how fast one member can post, so the site cannot be flooded."""
from functools import wraps

from django.shortcuts import render

from . import throttle


def limit(kind, number, seconds):
    def decorator(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if request.method == "POST" and request.user.is_authenticated:
                if not throttle.allow(f"post_{kind}", str(request.user.pk), number, seconds):
                    return render(request, "security/too_many.html", status=429)
            return view(request, *args, **kwargs)
        return wrapped
    return decorator
