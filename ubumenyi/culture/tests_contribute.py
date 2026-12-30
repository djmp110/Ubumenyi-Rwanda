"""Who may add content: teachers and admins, agents after a check, never students."""
from datetime import timedelta

from django.contrib.auth.models import Group, User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from community.models import Comment, Like
from culture.models import Country, CulturalStory, Event, MediaItem, Proverb
from learn.models import LiveSession
from portal.models import Membership
from security.testing import login_verified

PNG = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00"
       b"\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0\x00\x00\x03\x01\x01\x00\xc9\xfe\x92"
       b"\xef\x00\x00\x00\x00IEND\xaeB`\x82")

STORY = {"title": "A wedding at home", "category": "tradition",
         "content": "How our family celebrates a wedding, told by my grandmother."}


def event_form(title="Dance day"):
    soon = timezone.localtime() + timedelta(days=10)
    return {"title": title, "location": "Kigali", "starts_at": soon.strftime("%Y-%m-%dT%H:%M")}


class Base(TestCase):
    def setUp(self):
        call_command("setup_roles", verbosity=0)

    def person(self, name, group=None, role=None):
        user, created = User.objects.get_or_create(username=name, defaults={"is_staff": bool(group)})
        if created and group:
            user.groups.add(Group.objects.get(name=group))
        if created and not group:
            Membership.objects.create(user=user, role=role or "student")
        if user.is_staff:
            login_verified(self.client, user)
        else:
            self.client.force_login(user)
        return user

    def student(self):
        return self.person("sara")

    def agent(self):
        return self.person("aline", role="agent")

    def teacher(self):
        return self.person("tom", "Teacher")

    def admin(self):
        return self.person("anne", "Content admin")


class StudentTests(Base):
    def test_students_and_shareholders_cannot_add_content(self):
        for who in [self.student(), self.person("sam", role="shareholder")]:
            self.client.force_login(who)
            for address in [reverse("my_story_create"), reverse("story_create", args=[who.pk]),
                            reverse("event_create")]:
                with self.subTest(who=who.username, address=address):
                    self.assertEqual(self.client.get(address).status_code, 403)
                    self.assertEqual(self.client.post(address, STORY).status_code, 403)
        self.assertFalse(CulturalStory.objects.exists())

    def test_students_are_not_offered_buttons_to_add(self):
        self.student()
        for name, address in [("my_story_create", reverse("story_list")),
                              ("event_create", reverse("event_list")),
                              ("my_story_create", reverse("home"))]:
            with self.subTest(page=address):
                self.assertNotContains(self.client.get(address), f'href="{reverse(name)}"')

    def test_students_still_comment_and_like(self):
        self.teacher()
        self.client.post(reverse("my_story_create"), STORY)
        story = CulturalStory.objects.get()
        self.student()
        self.client.post(reverse("story_like", args=[story.pk]))
        self.client.post(reverse("comment_create", args=[story.pk]), {"body": "Thank you!"})
        self.assertEqual((Like.objects.count(), Comment.objects.count()), (1, 1))

    def test_an_old_story_can_be_deleted_but_not_rewritten(self):
        student = self.student()
        story = CulturalStory.objects.create(user=student, title="Old", content="x" * 30)
        self.assertEqual(self.client.get(reverse("story_update", args=[story.pk])).status_code, 403)
        page = self.client.get(story.get_absolute_url())
        self.assertNotContains(page, reverse("story_update", args=[story.pk]))
        self.client.post(reverse("story_delete", args=[story.pk]))
        self.assertFalse(CulturalStory.objects.exists())

    def test_students_cannot_make_live_sessions(self):
        self.student()
        address = reverse("manage_session_new")
        self.assertEqual(self.client.get(address).status_code, 403)
        self.assertEqual(self.client.post(address, {"title": "Mine"}).status_code, 403)
        self.assertFalse(LiveSession.objects.exists())
        self.teacher()
        self.assertEqual(self.client.get(address).status_code, 200)


class AgentTests(Base):
    def send_story(self):
        self.agent()
        self.client.post(reverse("my_story_create"), STORY)
        return CulturalStory.objects.get()

    def seen_by_a_student(self, address, text):
        self.student()
        return text in self.client.get(address).content.decode()

    def test_an_agents_story_waits_for_an_admin(self):
        story = self.send_story()
        self.assertEqual((story.is_hidden, story.is_waiting), (True, True))
        self.assertContains(self.client.get(story.get_absolute_url()), "Waiting for an admin")
        self.assertFalse(self.seen_by_a_student(reverse("story_list"), STORY["title"]))

    def test_approval_shows_it(self):
        story = self.send_story()
        self.admin()
        self.assertContains(self.client.get(reverse("manage_home")), STORY["title"])
        self.client.post(reverse("manage_story_review", args=[story.pk, "approve"]))
        story.refresh_from_db()
        self.assertEqual((story.is_hidden, story.is_waiting), (False, False))
        self.assertTrue(self.seen_by_a_student(reverse("story_list"), STORY["title"]))

    def test_refusal_keeps_it_hidden_and_out_of_the_queue(self):
        story = self.send_story()
        self.admin()
        self.client.post(reverse("manage_story_review", args=[story.pk, "refuse"]))
        story.refresh_from_db()
        self.assertEqual((story.is_hidden, story.is_waiting), (True, False))

    def test_teachers_and_agents_cannot_approve(self):
        story = self.send_story()
        address = reverse("manage_story_review", args=[story.pk, "approve"])
        for become in (self.agent, self.teacher):
            become()
            self.assertEqual(self.client.post(address).status_code, 403)
        story.refresh_from_db()
        self.assertTrue(story.is_hidden)

    def test_a_changed_story_is_checked_again(self):
        story = self.send_story()
        CulturalStory.objects.update(is_hidden=False, is_waiting=False)
        self.client.post(reverse("story_update", args=[story.pk]),
                         STORY | {"title": "Something else now"})
        story.refresh_from_db()
        self.assertEqual((story.title, story.is_hidden, story.is_waiting),
                         ("Something else now", True, True))

    def test_an_agents_event_waits_too(self):
        self.agent()
        self.client.post(reverse("event_create"), event_form())
        event = Event.objects.get()
        self.assertEqual((event.is_hidden, event.is_waiting), (True, True))
        self.assertEqual(self.client.get(event.get_absolute_url()).status_code, 200)
        self.assertFalse(self.seen_by_a_student(reverse("event_list"), "Dance day"))
        self.assertEqual(self.client.get(event.get_absolute_url()).status_code, 404)
        self.admin()
        self.client.post(reverse("manage_event_review", args=[event.pk, "approve"]))
        self.assertTrue(self.seen_by_a_student(reverse("event_list"), "Dance day"))

    def test_an_agents_picture_waits_in_the_library_review(self):
        self.agent()
        self.client.post(reverse("agent_picture"), {
            "title": "Agaseke", "credit": "My own photo",
            "file": SimpleUploadedFile("basket.png", PNG, "image/png")})
        item = MediaItem.objects.get()
        self.assertEqual((item.kind, item.status, item.author.username),
                         ("picture", "submitted", "aline"))

    def test_an_agents_picture_must_be_a_picture(self):
        self.agent()
        self.client.post(reverse("agent_picture"), {
            "title": "Not one", "credit": "me",
            "file": SimpleUploadedFile("basket.png", b"<script>alert(1)</script>", "image/png")})
        self.assertFalse(MediaItem.objects.exists())

    def test_only_agents_use_the_agents_picture_form(self):
        self.student()
        self.assertEqual(self.client.get(reverse("agent_picture")).status_code, 403)


class TeacherTests(Base):
    def test_a_teachers_story_and_event_show_at_once(self):
        self.teacher()
        self.client.post(reverse("my_story_create"), STORY)
        self.client.post(reverse("event_create"), event_form())
        self.assertFalse(CulturalStory.objects.get().is_hidden)
        self.assertFalse(Event.objects.get().is_hidden)

    def test_a_teacher_adds_events_proverbs_and_countries(self):
        self.teacher()
        self.client.post(reverse("manage_event_new"), event_form("Umuganda"))
        self.client.post(reverse("manage_proverb_new"), {
            "text": "Ifuni ibagara ubucuti ni akarenge.", "translation": "Friends visit.",
            "language": "Kinyarwanda"})
        self.client.post(reverse("manage_country_new"), {
            "name": "South Sudan", "region": "east", "capital": "Juba"})
        self.assertTrue(Event.objects.filter(title="Umuganda").exists())
        self.assertTrue(Proverb.objects.exists())
        self.assertEqual(Country.objects.get().slug, "south-sudan")

    def test_a_teacher_changes_only_their_own_events(self):
        other = Event.objects.create(title="Not mine", location="Huye",
                                     starts_at=timezone.now() + timedelta(days=3))
        self.teacher()
        self.assertEqual(
            self.client.get(reverse("manage_event_edit", args=[other.pk])).status_code, 404)
        self.assertEqual(
            self.client.post(reverse("manage_event_toggle", args=[other.pk])).status_code, 404)
        self.assertNotContains(self.client.get(reverse("manage_events")), "Not mine")
        self.admin()
        self.assertContains(self.client.get(reverse("manage_events")), "Not mine")
