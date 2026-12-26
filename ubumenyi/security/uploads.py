"""Checks on every uploaded file. The file's content is checked, not only its name."""
import io
import os
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image, ImageOps

MAX_PIXELS = 40_000_000
LIMITS_MB = {"image": 10, "video": 100, "audio": 20, "book": 25}


def random_name(folder, filename):
    """A file name nobody can guess, keeping only the extension."""
    return f"{folder}/{uuid4().hex}{os.path.splitext(filename)[1].lower()}"


def _is_new(file):
    """False for a file that is already saved: it was checked when it arrived."""
    return bool(file) and not getattr(file, "_committed", False)


def _start(file):
    file.seek(0)
    head = file.read(16)
    file.seek(0)
    return head


def _check_size(file, kind):
    if file.size > LIMITS_MB[kind] * 1024 * 1024:
        raise ValidationError(f"The file must be under {LIMITS_MB[kind]} MB.")


def _refuse():
    raise ValidationError("This file is not what its name says it is.")


def validate_picture(file):
    if not _is_new(file):
        return
    _check_size(file, "image")
    _start(file)
    try:
        image = Image.open(file)
        ok = image.format in ("JPEG", "PNG", "WEBP") and image.width * image.height <= MAX_PIXELS
        image.verify()
    except Exception:  # Pillow raises many kinds of error for a damaged file
        ok = False
    file.seek(0)
    if not ok:
        _refuse()


def validate_video(file):
    if not _is_new(file):
        return
    _check_size(file, "video")
    head = _start(file)
    if file.name.lower().endswith(".webm"):
        ok = head.startswith(b"\x1a\x45\xdf\xa3")
    else:
        ok = head[4:8] in (b"ftyp", b"moov", b"wide", b"mdat")
    if not ok:
        _refuse()


def validate_audio(file):
    if not _is_new(file):
        return
    _check_size(file, "audio")
    head = _start(file)
    ending = os.path.splitext(file.name)[1].lower()
    ok = {
        ".mp3": head.startswith(b"ID3") or (head[:1] == b"\xff" and head[1:2] >= b"\xe0"),
        ".ogg": head.startswith(b"OggS"),
        ".wav": head.startswith(b"RIFF") and head[8:12] == b"WAVE",
        ".m4a": head[4:8] == b"ftyp",
    }.get(ending, False)
    if not ok:
        _refuse()


def validate_pdf(file):
    if not _is_new(file):
        return
    _check_size(file, "book")
    if not _start(file).startswith(b"%PDF-"):
        _refuse()


def clean_photo(file):
    """Check a photo and remove hidden details such as the place it was taken."""
    if not _is_new(file):
        return file
    _check_size(file, "image")
    file.seek(0)
    image = Image.open(file)
    if image.width * image.height > MAX_PIXELS:
        raise ValidationError("This picture has too many pixels. Please make it smaller.")
    kind = image.format
    if kind not in ("JPEG", "PNG", "WEBP"):
        file.seek(0)
        return file
    image = ImageOps.exif_transpose(image)
    keep = {key: image.info[key] for key in ("transparency", "icc_profile") if key in image.info}
    image.info.clear()
    image.info.update(keep)
    if kind == "JPEG" and image.mode not in ("RGB", "L", "CMYK"):
        image = image.convert("RGB")
    out = io.BytesIO()
    options = {"quality": 90} if kind in ("JPEG", "WEBP") else {}
    if "icc_profile" in keep:
        options["icc_profile"] = keep["icc_profile"]
    image.save(out, format=kind, **options)
    return SimpleUploadedFile(file.name, out.getvalue(), f"image/{kind.lower()}")
