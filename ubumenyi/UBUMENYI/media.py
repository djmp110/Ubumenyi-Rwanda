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
from django.http import Http404, HttpResponse
from django.utils._os import safe_join
from django.views import static

RANGE = re.compile(r"^bytes=(\d*)-(\d*)$")
MOST = 4 * 1024 * 1024  # a player asks again for the rest of a very large file


def serve(request, path, document_root=None):
    wanted = RANGE.match(request.META.get("HTTP_RANGE", ""))
    if not wanted or wanted.groups() == ("", ""):
        response = static.serve(request, path, document_root)
        response["Accept-Ranges"] = "bytes"
        return response

    full_path = Path(safe_join(document_root, posixpath.normpath(path).lstrip("/")))
    if not full_path.is_file():
        raise Http404("No such file.")
    with full_path.open("rb") as file:
        size = file.seek(0, 2)
        first, last = wanted.groups()
        if first:
            start, end = int(first), min(int(last or size - 1), size - 1)
        else:  # the last N bytes
            start, end = max(0, size - int(last)), size - 1
        if start > end or start >= size:
            return HttpResponse(status=416, headers={"Content-Range": f"bytes */{size}"})
        end = min(end, start + MOST - 1)
        file.seek(start)
        part = file.read(end - start + 1)
    kind = mimetypes.guess_type(str(full_path))[0] or "application/octet-stream"
    return HttpResponse(part, status=206, content_type=kind, headers={
        "Content-Range": f"bytes {start}-{end}/{size}",
        "Content-Length": str(len(part)),
        "Accept-Ranges": "bytes",
    })


def uploaded(request, path):
    """An uploaded file. The login middleware has already stopped visitors."""
    if not settings.SERVE_MEDIA:
        raise Http404("No such file.")
    return serve(request, path, settings.MEDIA_ROOT)
