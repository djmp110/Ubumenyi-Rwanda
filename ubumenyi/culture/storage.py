"""Uploaded files kept in the database.

Some hosts, such as Render's free plan, erase their disk at every restart. Keeping the
pictures, books, videos and word recordings in the database means they stay.
"""
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.db.models import BinaryField
from django.db.models.functions import Substr
from django.utils.deconstruct import deconstructible
from django.utils.encoding import filepath_to_uri


@deconstructible
class DatabaseStorage(Storage):
    def _rows(self, name):
        from .models import StoredFile

        return StoredFile.objects.filter(name=name)

    def _value(self, name, field):
        value = self._rows(name).values_list(field, flat=True).first()
        if value is None:
            raise FileNotFoundError(name)
        return value

    def _open(self, name, mode="rb"):
        return ContentFile(bytes(self._value(name, "content")), name=name)

    def _save(self, name, content):
        from .models import StoredFile

        data = b"".join(content.chunks())
        StoredFile.objects.create(name=name, content=data, size=len(data))
        return name

    def part(self, name, start, length):
        """Only the bytes asked for, so a long video is not loaded whole."""
        piece = self._rows(name).values_list(
            Substr("content", start + 1, length, output_field=BinaryField()), flat=True).first()
        if piece is None:
            raise FileNotFoundError(name)
        return bytes(piece)

    def exists(self, name):
        return self._rows(name).exists()

    def delete(self, name):
        self._rows(name).delete()

    def size(self, name):
        return self._value(name, "size")

    def url(self, name):
        return settings.MEDIA_URL + filepath_to_uri(name)
