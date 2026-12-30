"""Running on Render: email over the web, the owner account, visitor addresses, settings."""
import json
import os
import subprocess
import sys
from io import StringIO
from unittest import mock

from django.conf import settings
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.core.management import CommandError, call_command
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings

from learn.models import Lesson

from . import throttle

BREVO = {"default": {"BACKEND": "security.brevo_email.EmailBackend",
                     "OPTIONS": {"api_key": "test-key"}}}


@override_settings(MAILERS=BREVO, DEFAULT_FROM_EMAIL="Ubumenyi <hello@example.com>")
class BrevoEmailTests(SimpleTestCase):
    def test_an_email_is_sent_to_brevo_over_https(self):
        with mock.patch("security.brevo_email.urlopen") as urlopen:
            sent = send_mail("Confirm", "Open this link", None, ["keza@example.com"])
        self.assertEqual(sent, 1)
        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "https://api.brevo.com/v3/smtp/email")
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(request.get_header("Api-key"), "test-key")
        self.assertEqual(json.loads(request.data), {
            "sender": {"name": "Ubumenyi", "email": "hello@example.com"},
            "to": [{"email": "keza@example.com"}],
            "subject": "Confirm",
            "textContent": "Open this link",
        })
        self.assertEqual(urlopen.call_args.kwargs["timeout"], 10)

    def test_a_refusal_is_not_counted_as_sent(self):
        with mock.patch("security.brevo_email.urlopen", side_effect=OSError("refused")):
            with self.assertRaises(OSError):
                send_mail("Confirm", "Open this link", None, ["keza@example.com"])


OWNER = {"DJANGO_SUPERUSER_USERNAME": "boss", "DJANGO_SUPERUSER_EMAIL": "boss@example.com",
         "DJANGO_SUPERUSER_PASSWORD": "a-long-test-pass-9"}


class OwnerTests(TestCase):
    def run_command(self, **env):
        with mock.patch.dict(os.environ, env):
            out = StringIO()
            call_command("ensure_owner", stdout=out)
        return out.getvalue()

    def test_the_owner_is_made_from_the_settings(self):
        self.run_command(**OWNER)
        boss = User.objects.get(username="boss")
        self.assertTrue(boss.is_superuser and boss.is_staff)
        self.assertTrue(boss.check_password("a-long-test-pass-9"))

    def test_running_again_never_changes_the_password(self):
        self.run_command(**OWNER)
        self.run_command(**{**OWNER, "DJANGO_SUPERUSER_PASSWORD": "another-long-pass-7"})
        self.assertTrue(User.objects.get(username="boss").check_password("a-long-test-pass-9"))

    def test_a_weak_password_is_refused(self):
        with self.assertRaisesMessage(CommandError, "too short"):
            self.run_command(**{**OWNER, "DJANGO_SUPERUSER_PASSWORD": "abc"})
        self.assertFalse(User.objects.exists())

    def test_without_settings_nothing_happens(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            call_command("ensure_owner", stdout=StringIO())
        self.assertFalse(User.objects.exists())


class FirstContentTests(TestCase):
    def test_later_deploys_do_not_bring_back_what_you_deleted(self):
        call_command("seed_content", only_if_empty=True, verbosity=0)
        self.assertTrue(Lesson.objects.exists())
        deleted = Lesson.objects.first()
        title, course = deleted.title, deleted.course
        deleted.delete()
        call_command("seed_content", only_if_empty=True, verbosity=0)
        self.assertFalse(Lesson.objects.filter(title=title, course=course).exists())


class VisitorAddressTests(SimpleTestCase):
    """On Render, Cloudflare stands in front: its header names the real visitor."""

    def address(self, **meta):
        return throttle.client_ip(RequestFactory().get("/", **meta))

    @override_settings(CLIENT_IP_HEADER="HTTP_CF_CONNECTING_IP", TRUSTED_PROXIES=1)
    def test_each_visitor_is_counted_alone(self):
        self.assertEqual(self.address(HTTP_CF_CONNECTING_IP="41.186.1.5",
                                      HTTP_X_FORWARDED_FOR="41.186.1.5, 172.70.1.1"),
                         "41.186.1.5")

    @override_settings(CLIENT_IP_HEADER="HTTP_CF_CONNECTING_IP", TRUSTED_PROXIES=1)
    def test_a_broken_header_is_not_used(self):
        self.assertEqual(self.address(HTTP_CF_CONNECTING_IP="not an address",
                                      HTTP_X_FORWARDED_FOR="172.70.1.1"), "172.70.1.1")

    @override_settings(CLIENT_IP_HEADER="", TRUSTED_PROXIES=0)
    def test_elsewhere_the_header_is_ignored(self):
        self.assertEqual(self.address(HTTP_CF_CONNECTING_IP="41.186.1.5",
                                      REMOTE_ADDR="10.0.0.2"), "10.0.0.2")


class SettingsFromRenderTests(SimpleTestCase):
    NAMES = ["DATABASE_URL", "BREVO_API_KEY", "DJANGO_EMAIL_HOST", "RENDER_EXTERNAL_HOSTNAME",
             "DJANGO_FILES_IN_DATABASE", "DJANGO_CLIENT_IP_HEADER"]

    def load(self, **env):
        clean = {k: v for k, v in os.environ.items() if k not in self.NAMES}
        code = ("import json; from UBUMENYI import settings as s; print(json.dumps({"
                "'engine': s.DATABASES['default']['ENGINE'], "
                "'host': s.DATABASES['default'].get('HOST'), "
                "'options': s.DATABASES['default'].get('OPTIONS', {}), "
                "'files': s.FILES_IN_DATABASE, 'serve': s.SERVE_MEDIA, "
                "'mail': s.MAILERS['default']['BACKEND'], 'ip': s.CLIENT_IP_HEADER}))")
        done = subprocess.run(
            [sys.executable, "-c", code], cwd=settings.BASE_DIR, capture_output=True, text=True,
            env={**clean, "DJANGO_DEBUG": "0", "DJANGO_SECRET_KEY": "x" * 50, **env})
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def test_on_your_computer_nothing_changes(self):
        loaded = self.load()
        self.assertEqual(loaded["engine"], "django.db.backends.sqlite3")
        self.assertFalse(loaded["files"])
        self.assertEqual(loaded["mail"], "security.console_email.EmailBackend")
        self.assertEqual(loaded["ip"], "")

    def test_on_render_with_neon_and_brevo(self):
        loaded = self.load(
            DATABASE_URL="postgresql://me:secret@ep-x.neon.tech/ubumenyi?sslmode=require",
            BREVO_API_KEY="k", RENDER_EXTERNAL_HOSTNAME="ubumenyi.onrender.com")
        self.assertEqual(loaded["engine"], "django.db.backends.postgresql")
        self.assertEqual(loaded["host"], "ep-x.neon.tech")
        self.assertEqual(loaded["options"]["sslmode"], "require")
        self.assertTrue(loaded["files"] and loaded["serve"])
        self.assertEqual(loaded["mail"], "security.brevo_email.EmailBackend")
        self.assertEqual(loaded["ip"], "HTTP_CF_CONNECTING_IP")
