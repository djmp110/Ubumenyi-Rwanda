import io
import re
import sqlite3
import tempfile
import time
import zipfile
from datetime import timedelta
from pathlib import Path
from unittest import skipUnless

import pyotp
from django.contrib.auth.models import Group, User
from django.core import mail
from django.core.mail.backends.base import BaseEmailBackend
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import connection
from django.test import Client, TestCase, TransactionTestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from community.models import Comment, ForumTopic
from culture.models import CulturalProfile, CulturalStory, Event
from portal.models import Membership
from learn.models import Course, Lesson

from .models import Attempt, AuditEvent, TwoFactor
from .testing import PASSWORD, login_verified


def make_user(name="keza", **extra):
    user = User.objects.create_user(
        username=name, password=PASSWORD, email=f"{name}@example.com", **extra)
    Membership.objects.create(user=user)  # already chose to be a student
    return user


def try_login(client, password=PASSWORD, username="keza", ip="10.0.0.1", url="login"):
    path = url if url.startswith("/") else reverse(url)
    return client.post(path, {"username": username, "password": password}, REMOTE_ADDR=ip)


def logged_in(client):
    return "_auth_user_id" in client.session


def wrong_code(device):
    real = {pyotp.TOTP(device.secret).at(int(time.time()) + drift) for drift in (-30, 0, 30)}
    return next(c for c in ("000000", "111111", "222222", "333333") if c not in real)


def enable_two_factor(user):
    return TwoFactor.objects.create(
        user=user, secret=pyotp.random_base32(), confirmed_at=timezone.now())


class LoginProtectionTests(TestCase):
    def setUp(self):
        self.user = make_user()

    def fail(self, times, **kwargs):
        for _ in range(times):
            try_login(self.client, password="wrong-password", **kwargs)

    def test_five_wrong_passwords_block_even_the_right_one(self):
        self.fail(5)
        response = try_login(self.client)
        self.assertFalse(logged_in(self.client))
        self.assertContains(response, "Too many failed tries")

    def test_the_real_owner_can_still_log_in_from_another_address(self):
        self.fail(5)
        try_login(self.client, ip="10.0.0.2")
        self.assertTrue(logged_in(self.client))

    def test_the_block_ends_after_fifteen_minutes(self):
        self.fail(5)
        Attempt.objects.update(created_at=timezone.now() - timedelta(minutes=16))
        try_login(self.client)
        self.assertTrue(logged_in(self.client))

    def test_one_address_trying_many_names_is_blocked(self):
        for number in range(20):
            self.fail(1, username=f"guess{number}")
        try_login(self.client)
        self.assertFalse(logged_in(self.client))

    def test_the_admin_login_is_protected_too(self):
        self.user.is_staff = True
        self.user.save()
        self.fail(5, url="/admin/login/")
        try_login(self.client, url="/admin/login/")
        self.assertFalse(logged_in(self.client))

    def test_a_good_login_resets_the_count(self):
        self.fail(4)
        try_login(self.client)
        self.client.logout()
        self.fail(4)
        try_login(self.client)
        self.assertTrue(logged_in(self.client))


class SignUpTests(TestCase):
    def data(self, **changes):
        data = {"username": "keza", "email": "keza@example.com", "password1": PASSWORD,
                "password2": PASSWORD, "consent": "on", "role": "student"}
        data.update(changes)
        return data

    def link(self):
        return re.search(r"/verify-email/[^\s]+", mail.outbox[-1].body).group()

    def test_new_account_must_confirm_the_email_first(self):
        response = self.client.post(reverse("signup"), self.data())
        self.assertRedirects(response, reverse("signup_done"))
        self.assertFalse(User.objects.get(username="keza").is_active)
        self.assertFalse(logged_in(self.client))
        self.assertEqual(mail.outbox[0].to, ["keza@example.com"])

    def test_confirming_the_link_activates_the_account(self):
        self.client.post(reverse("signup"), self.data())
        link = self.link()
        self.client.get(link)
        self.assertFalse(User.objects.get(username="keza").is_active, "opening is not confirming")
        self.client.post(link)
        self.assertTrue(User.objects.get(username="keza").is_active)
        try_login(self.client)
        self.assertTrue(logged_in(self.client))

    def test_a_new_user_signs_in_to_their_own_portal(self):
        self.client.post(reverse("signup"), self.data())
        self.client.post(self.link())
        response = self.client.post(
            reverse("login"), {"username": "keza", "password": PASSWORD}, follow=True)
        self.assertEqual(response.redirect_chain[-1][0], reverse("dashboard"))
        self.assertContains(response, "Student account")
        self.assertEqual(self.client.get(reverse("manage_home")).status_code, 403)

    def test_an_old_link_cannot_bring_back_a_blocked_account(self):
        self.client.post(reverse("signup"), self.data())
        link = self.link()
        self.client.post(link)
        User.objects.filter(username="keza").update(is_active=False)
        self.client.post(link)
        self.assertFalse(User.objects.get(username="keza").is_active)

    def test_a_changed_link_is_refused(self):
        self.client.post(reverse("signup"), self.data())
        self.client.post(self.link()[:-3] + "xx/")
        self.assertFalse(User.objects.get(username="keza").is_active)

    def test_the_privacy_notice_must_be_accepted(self):
        data = self.data()
        del data["consent"]
        response = self.client.post(reverse("signup"), data)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.exists())

    def test_an_email_already_in_use_is_not_revealed(self):
        make_user("owner")
        response = self.client.post(reverse("signup"), self.data(email="OWNER@example.com"))
        self.assertRedirects(response, reverse("signup_done"))
        self.assertFalse(User.objects.filter(username="keza").exists())
        self.assertIn("already", mail.outbox[0].body)

    def test_passwords_shorter_than_ten_characters_are_refused(self):
        self.client.post(reverse("signup"), self.data(password1="Xy7!kq2p", password2="Xy7!kq2p"))
        self.assertFalse(User.objects.exists())

    def test_passwords_are_stored_with_argon2(self):
        self.assertTrue(make_user().password.startswith("argon2"))

    def test_one_address_cannot_create_endless_accounts(self):
        for number in range(12):
            self.client.post(reverse("signup"), self.data(
                username=f"bot{number}", email=f"bot{number}@example.com"))
        self.assertEqual(User.objects.count(), 10)


class TwoFactorTests(TestCase):
    def setUp(self):
        self.user = make_user()

    def code(self, device, at=None):
        return pyotp.TOTP(device.secret).at(at or int(time.time()))

    def test_password_alone_does_not_open_the_account(self):
        enable_two_factor(self.user)
        try_login(self.client)
        response = self.client.get(reverse("dashboard"))
        self.assertRedirects(response, reverse("two_factor_verify") + "?next=/my/",
                             fetch_redirect_response=False)

    def test_the_right_code_opens_it(self):
        device = enable_two_factor(self.user)
        try_login(self.client)
        self.client.post(reverse("two_factor_verify"), {"code": self.code(device)})
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)

    def test_a_code_cannot_be_used_twice(self):
        device = enable_two_factor(self.user)
        code = self.code(device)
        try_login(self.client)
        self.client.post(reverse("two_factor_verify"), {"code": code})
        self.client.post(reverse("logout"))
        try_login(self.client)
        self.client.post(reverse("two_factor_verify"), {"code": code})
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)

    def test_guessing_codes_is_limited(self):
        device = enable_two_factor(self.user)
        try_login(self.client)
        for _ in range(5):
            self.client.post(reverse("two_factor_verify"), {"code": wrong_code(device)})
        self.client.post(reverse("two_factor_verify"), {"code": self.code(device)})
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)

    def test_setting_it_up_shows_recovery_codes_that_work_once(self):
        self.client.force_login(self.user)
        page = self.client.get(reverse("two_factor_setup"))
        self.assertContains(page, "<svg")
        device = TwoFactor.objects.get(user=self.user)
        self.assertContains(page, device.secret)
        done = self.client.post(reverse("two_factor_setup"),
                                {"password": PASSWORD, "code": self.code(device)})
        codes = done.context["recovery_codes"]
        self.assertEqual(len(codes), 8)
        device.refresh_from_db()
        self.assertIsNotNone(device.confirmed_at)
        self.assertNotIn(codes[0], str(device.recovery_hashes), "codes are not stored readable")

        for expected in (200, 302):
            self.client.post(reverse("logout"))
            try_login(self.client)
            self.client.post(reverse("two_factor_verify"), {"code": codes[0]})
            self.assertEqual(self.client.get(reverse("dashboard")).status_code, expected)

    def test_turning_it_off_needs_the_password_and_a_code(self):
        device = enable_two_factor(self.user)
        login_verified(self.client, self.user)
        self.client.post(reverse("two_factor_disable"),
                         {"password": "wrong", "code": self.code(device)})
        self.assertTrue(TwoFactor.objects.filter(user=self.user).exists())
        self.client.post(reverse("two_factor_disable"),
                         {"password": PASSWORD, "code": self.code(device)})
        self.assertFalse(TwoFactor.objects.filter(user=self.user).exists())

    def test_staff_must_set_it_up_before_doing_anything(self):
        self.client.force_login(make_user("boss", is_staff=True, is_superuser=True))
        for path in ("/admin/", "/", "/my/", "/manage/"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 302, path)
            self.assertTrue(response["Location"].startswith(reverse("two_factor_setup")), path)

    def test_staff_password_alone_does_not_open_the_admin(self):
        boss = make_user("boss", is_staff=True, is_superuser=True)
        enable_two_factor(boss)
        try_login(self.client, username="boss", url="/admin/login/")
        response = self.client.get("/admin/")
        self.assertTrue(response["Location"].startswith(reverse("two_factor_verify")))

    def test_a_lost_phone_can_be_reset_from_the_server(self):
        enable_two_factor(self.user)
        call_command("reset_two_factor", "keza", verbosity=0)
        self.assertFalse(TwoFactor.objects.filter(user=self.user).exists())


class SessionAndHeaderTests(TestCase):
    def test_an_idle_admin_is_logged_out(self):
        boss = make_user("boss", is_staff=True, is_superuser=True)
        login_verified(self.client, boss)
        self.client.get("/admin/")
        session = self.client.session
        session["last_seen"] = time.time() - 31 * 60
        session.save()
        self.client.get("/admin/")
        self.assertFalse(logged_in(self.client))

    def test_signed_in_pages_are_not_kept_by_the_browser(self):
        self.client.force_login(make_user())
        self.assertIn("no-store", self.client.get("/my/")["Cache-Control"])

    def test_security_headers_are_sent(self):
        response = self.client.get("/")
        policy = response["Content-Security-Policy"]
        self.assertIn("default-src 'self'", policy)
        self.assertIn("frame-ancestors 'none'", policy)
        self.assertNotIn("unsafe", policy)
        self.assertIn("camera=()", response["Permissions-Policy"])
        self.assertEqual(response["X-Frame-Options"], "DENY")
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")

    def test_pages_need_no_inline_code_that_the_policy_would_block(self):
        call_command("seed_content", verbosity=0)
        self.client.force_login(make_user())
        for path in ("/", "/learn/", "/my/", "/my/library/", "/my/stories/", "/library/", "/account/", "/forum/"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200, path)
            html = response.content.decode()
            self.assertIsNone(re.search(r"<script(?![^>]*(src=|application/json))", html), path)
            self.assertNotRegex(html, r"<[^>]+\sstyle=", path)
            self.assertNotRegex(html, r"<[^>]+\son[a-z]+=", path)


class PrivacyTests(TestCase):
    def setUp(self):
        self.user = make_user()
        other = make_user("other")
        CulturalStory.objects.create(user=self.user, title="My story", content="Something of mine here.")
        CulturalStory.objects.create(user=other, title="Not mine", content="Something of theirs here.")
        self.client.force_login(self.user)

    def test_download_my_data_needs_the_password_and_holds_only_mine(self):
        wrong = self.client.post(reverse("export_data"), {"password": "wrong"})
        self.assertNotIn("attachment", wrong.get("Content-Disposition", ""))
        response = self.client.post(reverse("export_data"), {"password": PASSWORD})
        self.assertIn("attachment", response["Content-Disposition"])
        text = response.content.decode()
        self.assertIn("My story", text)
        self.assertNotIn("Not mine", text)
        self.assertNotIn("argon2", text)

    def test_deleting_my_account_needs_the_password(self):
        self.client.post(reverse("delete_account"), {"password": "wrong"})
        self.assertTrue(User.objects.filter(username="keza").exists())
        self.client.post(reverse("delete_account"), {"password": PASSWORD})
        self.assertFalse(User.objects.filter(username="keza").exists())
        self.assertFalse(CulturalStory.objects.filter(title="My story").exists())

    def test_staff_accounts_are_not_self_deleted(self):
        boss = make_user("boss", is_staff=True)
        login_verified(self.client, boss)
        self.client.post(reverse("delete_account"), {"password": PASSWORD})
        self.assertTrue(User.objects.filter(username="boss").exists())

    def test_privacy_notice_names_the_rwandan_law(self):
        self.assertContains(self.client.get(reverse("privacy")), "058/2021")


class AuditTests(TestCase):
    def test_logins_good_and_bad_are_recorded(self):
        make_user()
        try_login(self.client, password="wrong-password")
        try_login(self.client)
        actions = set(AuditEvent.objects.values_list("action", flat=True))
        self.assertTrue({"login_failed", "login"} <= actions)

    def test_nobody_can_change_the_record_in_the_admin(self):
        boss = make_user("boss", is_staff=True, is_superuser=True)
        login_verified(self.client, boss)
        event = AuditEvent.objects.create(action="login", actor_name="boss")
        base = "/admin/security/auditevent/"
        self.assertEqual(self.client.get(base).status_code, 200)
        self.assertEqual(self.client.get(base + "add/").status_code, 403)
        self.assertEqual(self.client.post(f"{base}{event.pk}/delete/", {"post": "yes"}).status_code, 403)


class RoleTests(TestCase):
    def setUp(self):
        call_command("setup_roles", verbosity=0)
        self.course = Course.objects.create(title="History", slug="history")
        self.teacher = self.staff("teacher", "Teacher")
        self.editor = self.staff("editor", "Content admin")

    def staff(self, name, group):
        user = make_user(name, is_staff=True)
        user.groups.add(Group.objects.get(name=group))
        return user

    def lesson_form(self, **changes):
        data = {"course": self.course.pk, "title": "The kingdom", "slug": "the-kingdom",
                "order": 1, "title_rw": "", "intro": "", "body": "Text of the chapter.",
                "body_rw": "", "tip": "", "sources": "", "status": "draft"}
        for prefix in ("phrases", "questions"):
            data.update({f"{prefix}-TOTAL_FORMS": 0, f"{prefix}-INITIAL_FORMS": 0,
                         f"{prefix}-MIN_NUM_FORMS": 0, f"{prefix}-MAX_NUM_FORMS": 1000})
        data.update(changes)
        return data

    def add(self, **changes):
        return self.client.post("/admin/learn/lesson/add/", self.lesson_form(**changes))

    def test_a_teacher_can_write_a_draft(self):
        login_verified(self.client, self.teacher)
        self.add()
        lesson = Lesson.objects.get(slug="the-kingdom")
        self.assertEqual((lesson.status, lesson.author), ("draft", self.teacher))

    def test_a_teacher_cannot_publish(self):
        login_verified(self.client, self.teacher)
        self.add(status="published")
        self.assertFalse(Lesson.objects.filter(status="published").exists())

    def test_a_teacher_cannot_change_a_published_chapter(self):
        lesson = Lesson.objects.create(course=self.course, title="Live", slug="live",
                                       status="published", author=self.teacher)
        login_verified(self.client, self.teacher)
        response = self.client.post(f"/admin/learn/lesson/{lesson.pk}/change/",
                                    self.lesson_form(title="Changed", slug="live"))
        self.assertEqual(response.status_code, 403)

    def test_a_teacher_sees_only_their_own_chapters(self):
        Lesson.objects.create(course=self.course, title="Someone elses draft", slug="other",
                              author=self.editor)
        login_verified(self.client, self.teacher)
        self.assertNotContains(self.client.get("/admin/learn/lesson/"), "Someone elses draft")

    def test_a_content_admin_publishes_and_is_recorded_as_reviewer(self):
        login_verified(self.client, self.editor)
        self.add(status="published")
        lesson = Lesson.objects.get(slug="the-kingdom")
        self.assertEqual((lesson.status, lesson.reviewed_by), ("published", self.editor))
        self.assertIsNotNone(lesson.published_at)
        self.assertTrue(AuditEvent.objects.filter(action="chapter_published").exists())

    def test_content_admins_cannot_manage_user_accounts(self):
        login_verified(self.client, self.editor)
        self.assertEqual(self.client.get("/admin/auth/user/").status_code, 403)


class UploadTests(TestCase):
    def setUp(self):
        self.media = tempfile.TemporaryDirectory()
        self.addCleanup(self.media.cleanup)
        settings = override_settings(MEDIA_ROOT=self.media.name)
        settings.enable()
        self.addCleanup(settings.disable)
        login_verified(self.client, make_user("teacher", is_staff=True))  # may add stories

    def publish(self, **files):
        return self.client.post(reverse("my_story_create"), {
            "title": "With a file", "content": "A story that comes with a file.",
            "category": "tradition", "tags": "", **files})

    def photo_with_location(self):
        image = Image.new("RGB", (20, 10), "red")
        exif = image.getexif()
        exif[0x010E] = "SECRET-PLACE"
        buffer = io.BytesIO()
        image.save(buffer, "JPEG", exif=exif)
        return SimpleUploadedFile("home.jpg", buffer.getvalue(), "image/jpeg")

    def test_a_text_file_renamed_to_video_is_refused(self):
        self.publish(video=SimpleUploadedFile("clip.mp4", b"<script>alert(1)</script>", "video/mp4"))
        self.assertFalse(CulturalStory.objects.exists())

    def test_a_real_looking_video_is_accepted(self):
        self.publish(video=SimpleUploadedFile("clip.mp4", b"\0\0\0\x18ftypmp42" + b"\0" * 64))
        self.assertEqual(CulturalStory.objects.count(), 1)

    def test_hidden_information_is_removed_from_photos(self):
        self.publish(image=self.photo_with_location())
        story = CulturalStory.objects.get()
        with story.image.open("rb") as saved:
            self.assertNotIn(b"SECRET-PLACE", saved.read())

    def test_stored_file_names_cannot_be_guessed(self):
        self.publish(image=self.photo_with_location())
        name = Path(CulturalStory.objects.get().image.name).stem
        self.assertRegex(name, r"^[0-9a-f]{32}$")


@skipUnless(connection.vendor == "sqlite", "the backup command is for SQLite")
class BackupTests(TransactionTestCase):
    def test_backup_holds_the_database_and_uploads_and_is_private(self):
        with tempfile.TemporaryDirectory() as media, tempfile.TemporaryDirectory() as target:
            (Path(media) / "photo.jpg").write_bytes(b"picture")
            make_user()
            with override_settings(MEDIA_ROOT=media, BACKUP_DIR=Path(target)):
                call_command("backup", verbosity=0)
            made = list(Path(target).glob("*.zip"))
            self.assertEqual(len(made), 1)
            self.assertEqual(made[0].stat().st_mode & 0o077, 0)
            with zipfile.ZipFile(made[0]) as archive:
                self.assertIn("media/photo.jpg", archive.namelist())
                copy = Path(target) / "copy.sqlite3"
                copy.write_bytes(archive.read("db.sqlite3"))
            connection = sqlite3.connect(copy)
            self.addCleanup(connection.close)
            names = connection.execute("select username from auth_user").fetchall()
            self.assertEqual(names, [("keza",)])


class ModerationRightsTests(TestCase):
    """Being staff is not enough to act on other people's content."""

    def setUp(self):
        call_command("setup_roles", verbosity=0)
        self.member = make_user("member")
        self.profile, _ = CulturalProfile.objects.update_or_create(
            user=self.member, defaults={"bio": "My own words"})
        self.story = CulturalStory.objects.create(
            user=self.member, title="Mine", content="Original story text of the member.")
        self.hidden = CulturalStory.objects.create(
            user=self.member, title="Hidden one", content="x" * 40, is_hidden=True)
        self.comment = Comment.objects.create(user=self.member, story=self.story, body="Hi")
        self.topic = ForumTopic.objects.create(author=self.member, title="Q", body="?")
        self.event = Event.objects.create(
            title="Gathering", starts_at=timezone.now() + timedelta(days=2), location="Huye",
            created_by=self.member)

    def sign_in(self, group):
        user = make_user("helper", is_staff=True)
        user.groups.add(Group.objects.get(name=group))
        login_verified(self.client, user)
        return user

    def test_a_teacher_cannot_change_or_delete_what_others_wrote(self):
        self.sign_in("Teacher")
        self.client.post(reverse("forum_delete", args=[self.topic.pk]))
        self.client.post(reverse("comment_delete", args=[self.comment.pk]))
        self.client.post(reverse("event_delete", args=[self.event.pk]))
        self.client.post(reverse("story_delete", args=[self.story.pk]))
        self.client.post(reverse("story_update", args=[self.story.pk]), {
            "title": "Changed", "content": "Changed by somebody else entirely.",
            "category": "tradition"})
        self.client.post(reverse("profile_update", args=[self.profile.pk]), {
            "bio": "Changed", "cultural_role": "learner"})
        self.client.post(reverse("profile_delete", args=[self.profile.pk]))
        for thing in (self.topic, self.comment, self.event):
            self.assertTrue(type(thing).objects.filter(pk=thing.pk).exists(), type(thing).__name__)
        self.story.refresh_from_db()
        self.profile.refresh_from_db()
        self.assertEqual((self.story.title, self.profile.bio), ("Mine", "My own words"))

    def test_a_teacher_cannot_write_in_another_members_name(self):
        self.sign_in("Teacher")
        self.client.post(reverse("story_create", args=[self.member.pk]), {
            "title": "Fake", "content": "Words the member never wrote at all.",
            "category": "tradition"})
        self.assertFalse(CulturalStory.objects.filter(title="Fake").exists())

    def test_a_teacher_does_not_see_hidden_content(self):
        self.sign_in("Teacher")
        ForumTopic.objects.filter(pk=self.topic.pk).update(is_hidden=True)
        Event.objects.filter(pk=self.event.pk).update(is_hidden=True)
        for url in (reverse("story_detail", args=[self.hidden.pk]),
                    reverse("forum_topic", args=[self.topic.pk]),
                    reverse("event_detail", args=[self.event.pk])):
            self.assertEqual(self.client.get(url).status_code, 404, url)

    def test_a_content_admin_can_moderate(self):
        self.sign_in("Content admin")
        self.assertEqual(
            self.client.get(reverse("story_detail", args=[self.hidden.pk])).status_code, 200)
        self.client.post(reverse("forum_delete", args=[self.topic.pk]))
        self.assertFalse(ForumTopic.objects.exists())


class PrintedEmailTests(TestCase):
    def test_a_link_printed_in_the_terminal_can_be_copied_whole(self):
        from security.console_email import EmailBackend
        link = "http://127.0.0.1:8000/verify-email/" + "a" * 120 + "/"
        printed = io.StringIO()
        EmailBackend(stream=printed).send_messages(
            [mail.EmailMessage("Confirm", f"Open:\n{link}\n", to=["a@example.com"])])
        self.assertIn(f"\n{link}\n", printed.getvalue())

    def test_the_project_prints_emails_that_way_without_a_mail_server(self):
        from django.conf import settings
        import UBUMENYI.settings as project
        self.assertEqual(project.MAILERS["default"]["BACKEND"], "security.console_email.EmailBackend")


class BrokenMail(BaseEmailBackend):
    def send_messages(self, messages):
        raise OSError("the mail server is down")


@override_settings(MAILERS={"default": {"BACKEND": "security.tests.BrokenMail"}})
class MailServerDownTests(TestCase):
    def test_a_page_still_works_and_the_problem_is_logged(self):
        with self.assertLogs("security", "ERROR") as log:
            response = self.client.post(reverse("signup"), {
                "username": "ineza", "email": "ineza@example.com",
                "password1": PASSWORD, "password2": PASSWORD, "consent": "on",
                "role": "student"})
        self.assertRedirects(response, reverse("signup_done"))
        self.assertIn("email", log.output[0].lower())


class PasswordChangeLimitTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("keza", "keza@example.com", "Murakoze-Cyane-2026")
        self.client.force_login(self.user)

    def change(self, old):
        return self.client.post(reverse("password_change"), {
            "old_password": old,
            "new_password1": "Umusozi-Mwiza-2027",
            "new_password2": "Umusozi-Mwiza-2027",
        })

    def test_guessing_the_old_password_is_limited(self):
        for _ in range(5):
            self.change("wrong-password")
        response = self.change("Murakoze-Cyane-2026")
        self.assertEqual(response.status_code, 429)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Murakoze-Cyane-2026"))

    def test_the_admin_uses_the_same_limited_page(self):
        boss = User.objects.create_superuser("boss", "boss@example.com", "Murakoze-Cyane-2026")
        self.client.force_login(boss)
        session = self.client.session
        session["two_factor_ok"] = boss.pk
        session.save()
        response = self.client.get(reverse("admin:password_change"))
        self.assertRedirects(response, reverse("password_change"), fetch_redirect_response=False)


class CsrfTests(TestCase):
    """A form sent from another website has no token, so it must be refused."""

    def test_forms_without_the_token_are_refused(self):
        user = User.objects.create_user("keza", "keza@example.com", "Murakoze-Cyane-2026")
        browser = Client(enforce_csrf_checks=True)
        browser.force_login(user)
        for address in [reverse("password_change"), reverse("delete_account"),
                        reverse("logout"), reverse("login")]:
            with self.subTest(address=address):
                self.assertEqual(browser.post(address, {}).status_code, 403)
        self.assertTrue(User.objects.filter(pk=user.pk).exists())
