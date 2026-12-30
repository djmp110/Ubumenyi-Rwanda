"""Only people who are logged in may use the site."""
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import URLPattern, URLResolver, get_resolver, reverse

from learn.models import Lesson

from .testing import PASSWORD, login_verified

# Every page a visitor may open without an account. Adding to this list is a decision.
OPEN_TO_VISITORS = {
    "home",  # shows a welcome page only
    "signup", "signup_done", "resend_verification", "verify_email",
    "login", "admin_login",
    "password_reset", "password_reset_done", "password_reset_confirm",
    "password_reset_complete",
    "privacy",  # people read it before they join
    "about",  # what the platform is, for people deciding whether to join
    "certificate_check", "certificate_verify",  # an employer checking a certificate
    "service_worker", "manifest", "offline_page",  # no content, needed by the browser
}


def own_views(patterns):
    for pattern in patterns:
        if isinstance(pattern, URLResolver):
            if pattern.namespace != "admin":  # Django's admin has its own login
                yield from own_views(pattern.url_patterns)
        elif isinstance(pattern, URLPattern):
            yield pattern


class OnlyForMembersTests(TestCase):
    def sent_to_login(self, url, page="/login/"):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302, url)
        self.assertTrue(response.url.startswith(page + "?next="), f"{url} → {response.url}")

    def test_only_the_listed_pages_are_open_to_visitors(self):
        open_pages = {
            pattern.name or str(pattern.pattern)
            for pattern in own_views(get_resolver().url_patterns)
            if not getattr(pattern.callback, "login_required", True)
        }
        self.assertEqual(open_pages, OPEN_TO_VISITORS)

    def test_visitors_are_sent_to_log_in(self):
        for name in ["learn_home", "dictionary", "leaderboard", "library", "story_list",
                     "forum_list", "country_list", "event_list", "proverb_list",
                     "member_list", "live_session_list", "search"]:
            with self.subTest(page=name):
                self.sent_to_login(reverse(name))

    def test_chapters_saved_for_offline_need_an_account_too(self):
        self.sent_to_login(reverse("offline_lesson", args=[1]))

    def test_staff_pages_send_visitors_to_the_staff_login(self):
        self.sent_to_login(reverse("manage_home"), page="/manage/login/")
        self.sent_to_login(reverse("manage_chapters"), page="/manage/login/")

    def test_open_pages_work_without_an_account(self):
        for name in ["home", "signup", "login", "admin_login", "password_reset", "privacy",
                     "certificate_check", "service_worker", "manifest", "offline_page",
                     "password_reset_done", "password_reset_complete", "signup_done"]:
            with self.subTest(page=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_visitors_see_a_welcome_page_and_no_content(self):
        call_command("seed_content", verbosity=0)
        response = self.client.get(reverse("home"))
        self.assertTemplateUsed(response, "culture/welcome.html")
        self.assertContains(response, reverse("signup"))
        self.assertContains(response, reverse("login"))
        # The menu names the paths into the site, but no chapter, story or file is shown.
        for name in ["library", "story_list", "member_list", "proverb_list", "leaderboard",
                     "search"]:
            with self.subTest(link=name):
                self.assertNotContains(response, f'href="{reverse(name)}"')
                self.assertNotContains(response, f'action="{reverse(name)}"')
        for lesson in Lesson.objects.published():
            self.assertNotContains(response, lesson.get_absolute_url())
        self.assertNotContains(response, "/media/")

    def test_members_see_the_full_home_page(self):
        self.client.force_login(User.objects.create_user("keza", password=PASSWORD))
        response = self.client.get(reverse("home"))
        self.assertTemplateUsed(response, "culture/home.html")
        self.assertContains(response, f'href="{reverse("library")}"')

    def test_after_logging_in_the_page_you_wanted_opens(self):
        User.objects.create_user("keza", "keza@example.com", PASSWORD)
        address = self.client.get(reverse("library")).url
        response = self.client.post(address, {"username": "keza", "password": PASSWORD})
        self.assertRedirects(response, reverse("library"))


@override_settings(FILES_IN_DATABASE=False)  # files on disk; culture/tests_storage.py has the rest
class UploadedFileTests(TestCase):
    def setUp(self):
        folder = Path(settings.MEDIA_ROOT, "tests")
        folder.mkdir(parents=True, exist_ok=True)
        folder.joinpath("secret.mp3").write_bytes(b"ID3 secret")

    @override_settings(SERVE_MEDIA=True)
    def test_uploaded_files_need_an_account(self):
        url = "/media/tests/secret.mp3"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith("/login/"))
        self.client.force_login(User.objects.create_user("keza", password=PASSWORD))
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(b"".join(response.streaming_content), b"ID3 secret")

    @override_settings(SERVE_MEDIA=False)
    def test_django_does_not_serve_files_when_another_server_does(self):
        self.client.force_login(User.objects.create_user("keza", password=PASSWORD))
        self.assertEqual(self.client.get("/media/tests/secret.mp3").status_code, 404)
