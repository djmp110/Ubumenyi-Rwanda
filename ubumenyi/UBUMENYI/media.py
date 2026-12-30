"""Uploaded files, with support for jumping around in them.

Django's own file view always sends the whole file. Video players ask for parts of it, and
some phones will not play a video at all without that. On your own server let the web
server send these files (see SECURITY.md). SERVE_MEDIA says when Django does it.
"""
import mimetypes
import posixpath
import re
from pathlib import Path

from django.conf import settings
from django.core.files.storage import default_storage
from django.http import Http404, HttpResponse
from django.utils._os import safe_join
from django.views import static

RANGE = re.compile(r"^bytes=(\d*)-(\d*)$")
MOST = 4 * 1024 * 1024  # a player asks again for the rest of a very large file


def _asked(request):
    """The part a player asks for, as (first, last) text, or None for the whole file."""
    wanted = RANGE.match(request.META.get("HTTP_RANGE", ""))
    return wanted.groups() if wanted and wanted.groups() != ("", "") else None


def _span(asked, size):
    """Where the part starts and ends, or None when the file has no such part."""
    first, last = asked
    if first:
        start, end = int(first), min(int(last or size - 1), size - 1)
    else:  # the last N bytes
        start, end = max(0, size - int(last)), size - 1
    if start > end or start >= size:
        return None
    return start, min(end, start + MOST - 1)


def _no_such_part(size):
    return HttpResponse(status=416, headers={"Content-Range": f"bytes */{size}"})





def _part(name, part, start, end, size):
    return HttpResponse(part, status=206, content_type=_kind(name), headers={
        "Content-Range": f"bytes {start}-{end}/{size}",
        "Content-Length": str(len(part)),
        "Accept-Ranges": "bytes",
    })


def _kind(name):
    return mimetypes.guess_type(name)[0] or "application/octet-stream"


def serve(request, path, document_root=None):
    asked = _asked(request)
    if not asked:
        response = static.serve(request, path, document_root)
        response["Accept-Ranges"] = "bytes"
        return response

    full_path = Path(safe_join(document_root, posixpath.normpath(path).lstrip("/")))
    if not full_path.is_file():
        raise Http404("No such file.")
    with full_path.open("rb") as file:
        size = file.seek(0, 2)
        span = _span(asked, size)
        if not span:
            return _no_such_part(size)
        start, end = span
        file.seek(start)
        part = file.read(end - start + 1)
    return _part(str(full_path), part, start, end, size)


def from_database(request, name):
    try:
        size = default_storage.size(name)
        asked = _asked(request)
        if not asked:
            with default_storage.open(name) as file:
                response = HttpResponse(file.read(), content_type=_kind(name),
                                        headers={"Accept-Ranges": "bytes"})
        else:
            span = _span(asked, size)
            if not span:
                return _no_such_part(size)
            start, end = span
            part = default_storage.part(name, start, end - start + 1)
            response = _part(name, part, start, end, size)
    except FileNotFoundError:
        raise Http404("No such file.")
    # A stored name is never used twice, so the learner's device may keep its copy.
    response["Cache-Control"] = "private, max-age=31536000, immutable"
    return response


def uploaded(request, path):
    """An uploaded file. The login middleware has already stopped visitors."""
    if not settings.SERVE_MEDIA:
        raise Http404("No such file.")
    if settings.FILES_IN_DATABASE:
        return from_database(request, path)
    return serve(request, path, settings.MEDIA_ROOT)
