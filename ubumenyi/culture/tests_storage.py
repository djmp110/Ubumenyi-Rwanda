"""Uploaded files kept in the database, for hosts that erase their disk (Render free)."""
from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from learn.models import Phrase
from security.testing import PASSWORD, as_member, login_verified

from .models import MediaItem

IN_DATABASE = {
    "FILES_IN_DATABASE": True,
    "SERVE_MEDIA": True,
    "STORAGES": {
        "default": {"BACKEND": "culture.storage.DatabaseStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
}


@override_settings(**IN_DATABASE)
class DatabaseStorageTests(TestCase):
    def save(self, name="sounds/word.wav", data=b"0123456789"):
        return default_storage.save(name, ContentFile(data))

    def fetch(self, name, **headers):
        return self.client.get(default_storage.url(name), headers=headers)

    def test_a_saved_file_can_be_read_back(self):
        name = self.save()
        self.assertTrue(default_storage.exists(name))
        self.assertEqual(default_storage.size(name), 10)
        with default_storage.open(name) as file:
            self.assertEqual(file.read(), b"0123456789")
        self.assertEqual(default_storage.url(name), "/media/sounds/word.wav")

    def test_a_second_file_does_not_replace_the_first(self):
        first, second = self.save(), self.save(data=b"other")
        self.assertNotEqual(first, second)
        with default_storage.open(first) as file:
            self.assertEqual(file.read(), b"0123456789")

    def test_a_deleted_file_is_gone(self):
        name = self.save()
        default_storage.delete(name)
        self.assertFalse(default_storage.exists(name))
        with self.assertRaises(FileNotFoundError):
            default_storage.open(name)

    def test_a_member_gets_the_file_with_its_type(self):
        name = self.save()
        as_member(self.client)
        response = self.fetch(name)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"0123456789")
        self.assertIn(response["Content-Type"], ("audio/wav", "audio/x-wav"))
        self.assertEqual(response["Accept-Ranges"], "bytes")
        self.assertIn("private", response["Cache-Control"])

    def test_a_player_can_ask_for_part_of_it(self):
        name = self.save()
        as_member(self.client)
        for asked, got, told in [("bytes=2-5", b"2345", "bytes 2-5/10"),
                                 ("bytes=7-", b"789", "bytes 7-9/10"),
                                 ("bytes=-3", b"789", "bytes 7-9/10")]:
            with self.subTest(range=asked):
                response = self.fetch(name, Range=asked)
                self.assertEqual(response.status_code, 206)
                self.assertEqual(response.content, got)
                self.assertEqual(response["Content-Range"], told)
        self.assertEqual(self.fetch(name, Range="bytes=50-").status_code, 416)

    def test_a_visitor_must_log_in_first(self):
        response = self.fetch(self.save())
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response["Location"])

    def test_a_missing_file_is_not_found(self):
        as_member(self.client)
        self.assertEqual(self.client.get("/media/sounds/none.wav").status_code, 404)

    def test_the_sample_content_and_a_recording_work_from_the_database(self):
        call_command("seed_content", verbosity=0)
        owner = User.objects.create_superuser("boss", "boss@example.com", PASSWORD)
        login_verified(self.client, owner)
        word = Phrase.objects.filter(lesson__status="published").first()
        wav = b"RIFF$\x00\x00\x00WAVEfmt " + bytes(24)
        self.client.post(reverse("manage_sound_record", args=[word.pk]), {
            "audio": SimpleUploadedFile("word.wav", wav, content_type="audio/wav")})
        word.refresh_from_db()
        self.assertTrue(word.audio, "the recording was not saved")
        as_member(self.client)
        self.assertEqual(self.client.get(word.audio.url).content, wav)
        item = MediaItem.objects.filter(kind="video").first()
        self.assertEqual(self.client.get(item.file.url).status_code, 200)
