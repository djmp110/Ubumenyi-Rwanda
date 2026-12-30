import io
from datetime import timedelta

from django.contrib.auth.models import Group, User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from community.models import Comment, Report
from culture.models import Country, CulturalStory, Event, MediaItem, Proverb, SavedItem
from learn.models import Certificate, Course, Lesson, LiveSession, Pillar
from security.models import AuditEvent, TwoFactor
from portal.models import Membership
from security.testing import PASSWORD, as_member, login_verified

MEDIA = "/tmp/ubumenyi-test-media"


def picture_file(name="drum.png"):
    data = io.BytesIO()
    Image.new("RGB", (40, 30), "red").save(data, "PNG")
    return SimpleUploadedFile(name, data.getvalue(), "image/png")


def video_file(name="dance.mp4"):
    return SimpleUploadedFile(name, b"\x00\x00\x00\x18ftypmp42" + b"0" * 64, "video/mp4")


def pdf_file(name="book.pdf"):
    return SimpleUploadedFile(name, b"%PDF-1.4\n" + b"0" * 32, "application/pdf")


def member(name, role=None, **extra):
    """A learner, or with a role: "Teacher", "Content admin" or "owner"."""
    user = User.objects.create_user(name, f"{name}@example.com", PASSWORD, **extra)
    if role == "owner":
        user.is_staff = user.is_superuser = True
        user.save()
    elif role:
        user.is_staff = True
        user.save()
        user.groups.add(Group.objects.get(name=role))
    else:
        Membership.objects.create(user=user)  # already chose to be a student
    return user


@override_settings(MEDIA_ROOT=MEDIA)
class Base(TestCase):
    def setUp(self):
        call_command("setup_roles", verbosity=0)
        self.learner = member("keza")
        self.teacher = member("uwera", "Teacher")
        self.editor = member("mugisha", "Content admin")
        self.owner = member("boss", "owner")
        self.pillar = Pillar.objects.create(title="Arts", slug="arts")
        self.course = Course.objects.create(
            title="Music", slug="music", subject="culture", pillar=self.pillar)

    def chapter(self, status="draft", author=None, title="Drums"):
        return Lesson.objects.create(
            course=self.course, title=title, slug=title.lower(), body="About drums.",
            status=status, author=author)

    def chapter_data(self, **change):
        data = {
            "course": self.course.pk, "title": "Inanga", "order": 1, "intro": "A harp-like zither.",
            "body": "The inanga is played while singing.", "body_rw": "", "title_rw": "",
            "tip": "", "sources": "",
            "questions-TOTAL_FORMS": "1", "questions-INITIAL_FORMS": "0",
            "questions-MIN_NUM_FORMS": "0", "questions-MAX_NUM_FORMS": "1000",
            "questions-0-prompt": "What is the inanga?",
            "questions-0-correct_answer": "A string instrument",
            "questions-0-wrong_answer_1": "A drum",
            "questions-0-wrong_answer_2": "", "questions-0-wrong_answer_3": "",
            "phrases-TOTAL_FORMS": "1", "phrases-INITIAL_FORMS": "0",
            "phrases-MIN_NUM_FORMS": "0", "phrases-MAX_NUM_FORMS": "1000",
            "phrases-0-kinyarwanda": "", "phrases-0-english": "", "phrases-0-note": "",
        }
        data.update(change)
        return data


class TwoPortalTests(Base):
    def log_in(self, name, address="login", **query):
        url = reverse(address)
        if query:
            url += "?next=" + query["next"]
        return self.client.post(url, {"username": name, "password": PASSWORD})

    def test_a_user_lands_on_the_user_portal(self):
        self.assertRedirects(self.log_in("keza"), reverse("dashboard"),
                             fetch_redirect_response=False)

    def test_an_admin_lands_on_the_admin_portal(self):
        for name in ("uwera", "mugisha", "boss"):
            with self.subTest(name=name):
                self.client.logout()
                self.assertRedirects(self.log_in(name), reverse("manage_home"),
                                     fetch_redirect_response=False)

    def test_the_page_asked_for_is_kept_but_never_another_website(self):
        self.assertRedirects(self.log_in("keza", next="/stories/"), "/stories/",
                             fetch_redirect_response=False)
        self.client.logout()
        self.assertRedirects(self.log_in("keza", next="https://evil.example/"),
                             reverse("dashboard"), fetch_redirect_response=False)

    def test_the_admin_sign_in_page_refuses_users(self):
        response = self.log_in("keza", "admin_login")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertRedirects(self.log_in("uwera", "admin_login"), reverse("manage_home"),
                             fetch_redirect_response=False)

    def test_a_visitor_is_sent_to_the_admin_sign_in(self):
        response = self.client.get(reverse("manage_home"))
        self.assertRedirects(response, reverse("admin_login") + "?next=/manage/",
                             fetch_redirect_response=False)

    def test_a_user_cannot_open_the_admin_portal(self):
        self.client.force_login(self.learner)
        for name in ("manage_home", "manage_chapters", "manage_media", "manage_users",
                     "manage_reports", "manage_certificates", "manage_activity"):
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 403)

    def test_an_admin_is_sent_from_the_user_portal_to_the_admin_portal(self):
        login_verified(self.client, self.teacher)
        self.assertRedirects(self.client.get(reverse("dashboard")), reverse("manage_home"),
                             fetch_redirect_response=False)

    def test_the_old_dashboard_address_still_works(self):
        self.client.force_login(self.learner)
        self.assertRedirects(self.client.get("/dashboard/"), reverse("dashboard"),
                             fetch_redirect_response=False)

    def test_each_role_opens_only_its_own_sections(self):
        everyone = ["manage_home", "manage_chapters", "manage_chapter_new", "manage_media",
                    "manage_media_new", "manage_sessions", "manage_session_new",
                    "manage_events", "manage_event_new", "manage_countries",
                    "manage_country_new", "manage_proverbs", "manage_proverb_new"]
        editors = ["manage_reports", "manage_activity"]
        owner_only = ["manage_users", "manage_certificates"]
        allowed = {self.teacher: everyone, self.editor: everyone + editors,
                   self.owner: everyone + editors + owner_only}
        for user, sections in allowed.items():
            login_verified(self.client, user)
            for name in everyone + editors + owner_only:
                with self.subTest(user=user.username, name=name):
                    expected = 200 if name in sections else 403
                    self.assertEqual(self.client.get(reverse(name)).status_code, expected)


class TeacherChapterTests(Base):
    def setUp(self):
        super().setUp()
        login_verified(self.client, self.teacher)

    def act(self, lesson, action):
        return self.client.post(reverse("manage_chapter_action", args=[lesson.pk, action]))

    def test_a_new_chapter_is_a_draft_with_its_quiz(self):
        data = self.chapter_data(status="published", video=video_file(), picture=picture_file())
        self.client.post(reverse("manage_chapter_new"), data)
        lesson = Lesson.objects.get(title="Inanga")
        self.assertEqual(lesson.status, "draft")
        self.assertEqual(lesson.author, self.teacher)
        self.assertEqual(lesson.questions.count(), 1)
        self.assertTrue(lesson.video and lesson.picture)

    def test_a_teacher_sends_a_chapter_for_review_but_cannot_publish(self):
        lesson = self.chapter(author=self.teacher)
        self.assertEqual(self.act(lesson, "publish").status_code, 403)
        self.act(lesson, "submit")
        lesson.refresh_from_db()
        self.assertEqual(lesson.status, "submitted")

    def test_a_published_chapter_is_locked_for_the_teacher(self):
        lesson = self.chapter(status="published", author=self.teacher)
        url = reverse("manage_chapter_edit", args=[lesson.pk])
        self.assertEqual(self.client.post(url, self.chapter_data()).status_code, 403)

    def test_a_teacher_cannot_open_someone_elses_chapter(self):
        lesson = self.chapter(author=self.editor)
        url = reverse("manage_chapter_edit", args=[lesson.pk])
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.act(lesson, "submit").status_code, 404)

    def test_a_teacher_plans_a_live_session(self):
        start = timezone.localtime() + timedelta(days=3)
        self.client.post(reverse("manage_session_new"), {
            "title": "Drumming evening", "description": "Bring your questions.",
            "starts_at": start.strftime("%Y-%m-%dT%H:%M"), "duration_minutes": 60,
            "location": "Kigali", "join_url": "https://meet.example.org/drums",
        })
        self.assertEqual(LiveSession.objects.get().host, self.teacher)


class WordTests(Base):
    def test_a_teacher_adds_words_with_the_chapter(self):
        login_verified(self.client, self.teacher)
        self.client.post(reverse("manage_chapter_new"), self.chapter_data(**{
            "phrases-0-kinyarwanda": "ingoma", "phrases-0-english": "drum"}))
        lesson = Lesson.objects.get(title="Inanga")
        self.assertEqual([(w.kinyarwanda, w.english) for w in lesson.phrases.all()],
                         [("ingoma", "drum")])
        self.assertContains(
            self.client.get(reverse("manage_chapter_edit", args=[lesson.pk])), "ingoma")

    def test_a_new_word_goes_after_the_words_already_there(self):
        lesson = self.chapter(author=self.teacher)
        old = lesson.phrases.create(kinyarwanda="amashyi", english="clapping", order=4)
        login_verified(self.client, self.teacher)
        self.client.post(reverse("manage_chapter_edit", args=[lesson.pk]), self.chapter_data(**{
            "title": "Drums", "questions-TOTAL_FORMS": "0",
            "phrases-TOTAL_FORMS": "2", "phrases-INITIAL_FORMS": "1",
            "phrases-0-id": old.pk, "phrases-0-kinyarwanda": "amashyi",
            "phrases-0-english": "clapping",
            "phrases-1-kinyarwanda": "imbyino", "phrases-1-english": "dance",
        }))
        self.assertEqual([w.kinyarwanda for w in lesson.phrases.all()], ["amashyi", "imbyino"])


class ProverbTests(Base):
    def data(self, **change):
        data = {"text": "Akabando k'iminsi", "translation": "A walking stick for old age",
                "meaning": "Prepare early.", "language": "Kinyarwanda"}
        data.update(change)
        return data

    def test_a_content_admin_adds_and_changes_a_proverb(self):
        login_verified(self.client, self.editor)
        self.client.post(reverse("manage_proverb_new"), self.data())
        proverb = Proverb.objects.get()
        self.client.post(reverse("manage_proverb_edit", args=[proverb.pk]),
                         self.data(meaning="Save for later."))
        proverb.refresh_from_db()
        self.assertEqual(proverb.meaning, "Save for later.")
        self.assertContains(self.client.get(reverse("manage_proverbs")), "Akabando")
        self.assertContains(self.client.get(reverse("manage_home")), reverse("manage_proverbs"))

    def test_a_teacher_adds_a_proverb_too(self):
        login_verified(self.client, self.teacher)
        self.client.post(reverse("manage_proverb_new"), self.data())
        self.assertEqual(Proverb.objects.count(), 1)

    def test_users_cannot_change_proverbs(self):
        login_verified(self.client, self.learner)
        self.assertEqual(
            self.client.post(reverse("manage_proverb_new"), self.data()).status_code, 403)
        self.assertFalse(Proverb.objects.exists())


class EditorTests(Base):
    def setUp(self):
        super().setUp()
        login_verified(self.client, self.editor)

    def act(self, lesson, action):
        return self.client.post(reverse("manage_chapter_action", args=[lesson.pk, action]))

    def test_waiting_chapters_are_listed_then_published(self):
        lesson = self.chapter(status="submitted", author=self.teacher)
        self.assertContains(self.client.get(reverse("manage_home")), "Drums")
        self.act(lesson, "publish")
        lesson.refresh_from_db()
        self.assertEqual((lesson.status, lesson.reviewed_by), ("published", self.editor))
        self.assertTrue(AuditEvent.objects.filter(action="chapter_published").exists())

    def test_a_chapter_can_be_sent_back(self):
        lesson = self.chapter(status="submitted", author=self.teacher)
        self.act(lesson, "send_back")
        lesson.refresh_from_db()
        self.assertEqual(lesson.status, "draft")

    def test_an_action_needs_a_form_not_a_link(self):
        lesson = self.chapter(status="submitted")
        url = reverse("manage_chapter_action", args=[lesson.pk, "publish"])
        self.assertEqual(self.client.get(url).status_code, 405)

    def test_a_reported_comment_can_be_hidden(self):
        story = CulturalStory.objects.create(user=self.learner, title="A story", content="x" * 30)
        comment = Comment.objects.create(story=story, user=self.learner, body="Rude words")
        report = Report.objects.create(reporter=self.teacher, comment=comment, reason="abuse")
        self.assertContains(self.client.get(reverse("manage_reports")), "Rude words")
        self.client.post(reverse("manage_report_action", args=[report.pk, "hide"]))
        comment.refresh_from_db()
        report.refresh_from_db()
        self.assertTrue(comment.is_hidden and report.resolved)

    def test_an_event_can_be_added_and_taken_off_the_site(self):
        start = timezone.localtime() + timedelta(days=10)
        self.client.post(reverse("manage_event_new"), {
            "title": "Drum festival", "description": "", "location": "Huye",
            "starts_at": start.strftime("%Y-%m-%dT%H:%M"), "picture": picture_file(),
        })
        event = Event.objects.get()
        self.client.post(reverse("manage_event_toggle", args=[event.pk]))
        event.refresh_from_db()
        self.assertTrue(event.is_hidden)


class OwnerTests(Base):
    def setUp(self):
        super().setUp()
        login_verified(self.client, self.owner)

    def change(self, user, **data):
        return self.client.post(reverse("manage_user", args=[user.pk]), data)

    def test_changing_a_role_asks_for_the_password_again(self):
        self.change(self.learner, do="role", role="teacher", password="wrong-password")
        self.learner.refresh_from_db()
        self.assertFalse(self.learner.is_staff)
        self.change(self.learner, do="role", role="teacher", password=PASSWORD)
        self.learner.refresh_from_db()
        self.assertTrue(self.learner.is_staff)
        self.assertEqual([g.name for g in self.learner.groups.all()], ["Teacher"])

    def test_a_staff_role_can_be_removed(self):
        self.change(self.teacher, do="role", role="student", password=PASSWORD)
        self.teacher.refresh_from_db()
        self.assertFalse(self.teacher.is_staff)
        self.assertEqual(self.teacher.groups.count(), 0)

    def test_blocking_and_resetting_two_step_login(self):
        TwoFactor.objects.create(user=self.teacher, secret="A" * 32, confirmed_at=timezone.now())
        self.change(self.teacher, do="reset", password=PASSWORD)
        self.assertFalse(TwoFactor.objects.filter(user=self.teacher).exists())
        self.change(self.teacher, do="block", password=PASSWORD)
        self.teacher.refresh_from_db()
        self.assertFalse(self.teacher.is_active)

    def test_the_owner_cannot_lock_themselves_out(self):
        self.change(self.owner, do="block", password=PASSWORD)
        self.change(self.owner, do="role", role="student", password=PASSWORD)
        self.owner.refresh_from_db()
        self.assertTrue(self.owner.is_active and self.owner.is_staff)

    def test_a_certificate_can_be_cancelled_and_restored(self):
        certificate = Certificate.objects.create(
            user=self.learner, pillar=self.pillar, name="Keza", code="UB-AAAA")
        url = reverse("manage_certificate_toggle", args=[certificate.pk])
        self.client.post(url)
        certificate.refresh_from_db()
        self.assertTrue(certificate.revoked)
        self.client.post(url)
        certificate.refresh_from_db()
        self.assertFalse(certificate.revoked)


class LibraryTests(Base):
    def item(self, kind="picture", status="published", author=None, title="Royal drum"):
        files = {"picture": picture_file, "video": video_file, "book": pdf_file}
        return MediaItem.objects.create(
            kind=kind, title=title, status=status, author=author, file=files[kind]())

    def upload(self, **data):
        base = {"kind": "picture", "title": "Basket", "description": "A basket.",
                "credit": "My own photo"}
        base.update(data)
        return self.client.post(reverse("manage_media_new"), base)

    def test_visitors_see_only_published_items(self):
        as_member(self.client)
        self.item(title="Royal drum")
        hidden = self.item(status="draft", title="Secret draft")
        response = self.client.get(reverse("library"))
        self.assertContains(response, "Royal drum")
        self.assertNotContains(response, "Secret draft")
        self.assertEqual(self.client.get(hidden.get_absolute_url()).status_code, 404)

    def test_the_library_can_be_filtered_by_kind(self):
        as_member(self.client)
        self.item(title="Royal drum")
        self.item("video", title="Dance clip")
        response = self.client.get(reverse("library") + "?kind=video")
        self.assertContains(response, "Dance clip")
        self.assertNotContains(response, "Royal drum")

    def test_video_and_book_pages_offer_the_file(self):
        as_member(self.client)
        video, book = self.item("video"), self.item("book", title="Book")
        self.assertContains(self.client.get(video.get_absolute_url()), "<video")
        self.assertContains(self.client.get(book.get_absolute_url()), book.file.url)

    def test_a_teachers_upload_waits_for_review(self):
        login_verified(self.client, self.teacher)
        self.upload(file=picture_file())
        item = MediaItem.objects.get(title="Basket")
        self.assertEqual((item.status, item.author), ("draft", self.teacher))
        url = reverse("manage_media_action", args=[item.pk, "publish"])
        self.assertEqual(self.client.post(url).status_code, 403)
        self.client.post(reverse("manage_media_action", args=[item.pk, "submit"]))
        login_verified(self.client, self.editor)
        self.client.post(url)
        item.refresh_from_db()
        self.assertEqual(item.status, "published")

    def test_a_file_that_does_not_match_its_kind_is_refused(self):
        login_verified(self.client, self.teacher)
        fake = SimpleUploadedFile("notes.mp4", b"just some text", "video/mp4")
        for kind, file in [("video", fake), ("picture", pdf_file()), ("book", picture_file()),
                           ("audio", video_file())]:
            with self.subTest(kind=kind):
                self.assertEqual(self.upload(kind=kind, file=file).status_code, 200)
        self.assertEqual(MediaItem.objects.count(), 0)

    def test_another_picture_type_renamed_is_refused(self):
        login_verified(self.client, self.teacher)
        data = io.BytesIO()
        Image.new("RGB", (4, 4), "red").save(data, "GIF")
        fake = SimpleUploadedFile("drum.png", data.getvalue(), "image/png")
        self.assertEqual(self.upload(file=fake).status_code, 200)
        self.assertEqual(MediaItem.objects.count(), 0)

    def test_hidden_details_are_removed_from_a_library_photo(self):
        login_verified(self.client, self.teacher)
        exif = Image.Exif()
        exif[0x010E] = "SECRET-PLACE"
        data = io.BytesIO()
        Image.new("RGB", (8, 8), "red").save(data, "JPEG", exif=exif)
        self.upload(file=SimpleUploadedFile("hill.jpg", data.getvalue(), "image/jpeg"))
        with MediaItem.objects.get().file.open("rb") as saved:
            self.assertNotIn(b"SECRET-PLACE", saved.read())

    def test_a_user_keeps_a_private_list_of_favourites(self):
        item = self.item()
        self.client.force_login(self.learner)
        url = reverse("media_save", args=[item.pk])
        self.client.post(url)
        self.assertContains(self.client.get(reverse("my_library")), "Royal drum")
        other = member("ineza")
        self.client.force_login(other)
        self.assertNotContains(self.client.get(reverse("my_library")), "Royal drum")
        self.client.force_login(self.learner)
        self.client.post(url)
        self.assertFalse(SavedItem.objects.exists())

    def test_saved_items_are_in_the_data_download(self):
        from security.privacy import export
        SavedItem.objects.create(user=self.learner, item=self.item())
        self.assertEqual(export(self.learner)["saved_from_library"][0]["item__title"],
                         "Royal drum")


class PortalPageTests(Base):
    """Every admin page renders for the owner and needs no inline code."""

    def test_every_admin_page_renders(self):
        call_command("seed_content", verbosity=0)
        lesson = self.chapter(status="submitted", author=self.teacher)
        session = LiveSession.objects.create(title="Songs", host=self.teacher,
                                             starts_at=timezone.now() + timedelta(days=3))
        event = Event.objects.create(title="Umuganura", location="Nyanza", created_by=self.learner,
                                     starts_at=timezone.now() + timedelta(days=9), description="Harvest.")
        login_verified(self.client, self.owner)
        pages = [reverse(name) for name in (
            "manage_home", "manage_chapters", "manage_chapter_new", "manage_media", "manage_media_new",
            "manage_sessions", "manage_session_new", "manage_events", "manage_event_new",
            "manage_countries", "manage_reports", "manage_users", "manage_certificates", "manage_activity",
            "manage_proverbs", "manage_proverb_new")]
        pages += [reverse("manage_chapter_edit", args=[lesson.pk]),
                  reverse("manage_session_edit", args=[session.pk]),
                  reverse("manage_event_edit", args=[event.pk]),
                  reverse("manage_country_edit", args=[Country.objects.first().pk]),
                  reverse("manage_user", args=[self.teacher.pk])]
        for path in pages:
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200, path)
            html = response.content.decode()
            self.assertNotRegex(html, r"<[^>]+\sstyle=", path)
            self.assertNotRegex(html, r"<[^>]+\son[a-z]+=", path)

    def test_each_portal_links_to_itself_from_the_menu(self):
        self.client.force_login(self.learner)
        self.assertContains(self.client.get("/"), "My portal")
        self.assertNotContains(self.client.get("/"), "Admin portal")
        self.client.logout()
        login_verified(self.client, self.teacher)
        self.assertContains(self.client.get("/"), "Admin portal")
        self.assertNotContains(self.client.get("/"), "My portal")
