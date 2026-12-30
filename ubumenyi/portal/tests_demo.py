"""`seed_demo` makes example accounts so each portal can be tried. Development only."""
import io
import re

from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from community.models import ForumTopic, Message, Report
from culture.models import CulturalStory, Event, MediaItem, SavedItem
from learn.models import Certificate, Lesson, LiveSession, Note
from portal.models import Membership, Suggestion
from security.testing import login_verified

NAMES = ["demo_learner", "demo_friend", "demo_teacher", "demo_admin", "demo_agent",
         "demo_shareholder"]


def run(*args):
    out = io.StringIO()
    call_command("seed_demo", *args, stdout=out)
    return out.getvalue()


def passwords(text):
    return dict(re.findall(r"^\s+(demo_\w+)\s+(\S+)", text, re.M))


@override_settings(DEBUG=True)
class DemoTests(TestCase):
    def test_it_is_refused_on_a_live_site(self):
        with override_settings(DEBUG=False), self.assertRaises(CommandError):
            run()
        self.assertFalse(User.objects.exists())

    def test_each_kind_of_account_can_sign_in_with_the_printed_password(self):
        secrets = passwords(run())
        self.assertEqual(sorted(secrets), sorted(NAMES))
        request = RequestFactory().post("/login/")
        for name, password in secrets.items():
            self.assertGreaterEqual(len(password), 12)
            self.assertIsNotNone(authenticate(request, username=name, password=password), name)
        roles = {u.username: (u.is_staff, u.is_superuser, [g.name for g in u.groups.all()])
                 for u in User.objects.all()}
        self.assertEqual(roles["demo_learner"], (False, False, []))
        self.assertEqual(roles["demo_teacher"], (True, False, ["Teacher"]))
        self.assertEqual(roles["demo_admin"], (True, False, ["Content admin"]))

    def test_every_role_has_an_account_ready_to_use(self):
        run()
        roles = {m.user.username: m.role for m in Membership.objects.select_related("user")}
        self.assertEqual(roles, {
            "demo_learner": "student", "demo_friend": "student", "demo_teacher": "teacher",
            "demo_admin": "admin", "demo_agent": "agent", "demo_shareholder": "shareholder"})
        for name, page in [("demo_learner", "dashboard"), ("demo_agent", "agent_invite"),
                           ("demo_shareholder", "site_numbers")]:
            with self.subTest(name=name):
                self.client.force_login(User.objects.get(username=name))
                self.assertEqual(self.client.get(reverse(page)).status_code, 200)

    def test_the_agent_and_the_shareholder_have_examples(self):
        run()
        agent = User.objects.get(username="demo_agent")
        self.assertTrue(CulturalStory.objects.filter(user=agent, is_waiting=True).exists())
        self.assertTrue(Event.objects.filter(created_by=agent, is_waiting=True).exists())
        self.assertTrue(MediaItem.objects.filter(author=agent, status="submitted").exists())
        self.assertTrue(Membership.objects.filter(invited_by=agent).exists())
        self.assertTrue(Suggestion.objects.filter(user__username="demo_shareholder").exists())

    def test_passwords_differ_every_time(self):
        first, second = passwords(run()), passwords(run())
        self.assertNotEqual(first["demo_teacher"], second["demo_teacher"])

    def test_every_feature_has_an_example(self):
        run()
        learner = User.objects.get(username="demo_learner")
        self.assertTrue(CulturalStory.objects.filter(user=learner).exclude(image="").exists())
        self.assertTrue(CulturalStory.objects.filter(user=learner).exclude(video="").exists())
        self.assertTrue(ForumTopic.objects.filter(replies__isnull=False).exists())
        self.assertTrue(LiveSession.objects.filter(attendees=learner).exists())
        self.assertTrue(Note.objects.filter(user=learner).exists())
        self.assertTrue(SavedItem.objects.filter(user=learner).exists())
        self.assertTrue(Certificate.objects.filter(user=learner).exists())
        self.assertTrue(Message.objects.filter(recipient=learner).exists())
        self.assertTrue(Event.objects.filter(created_by=learner).exclude(picture="").exists())
        self.assertTrue(learner.notifications.exists())
        self.assertTrue(Lesson.objects.filter(status="draft",
                                              author__username="demo_teacher").exists())
        self.assertTrue(Lesson.objects.filter(status="submitted").exists())
        self.assertTrue(MediaItem.objects.filter(status="submitted").exists())
        self.assertTrue(Report.objects.filter(resolved=False).exists())

    def test_the_admin_overview_has_work_waiting(self):
        run()
        login_verified(self.client, User.objects.get(username="demo_admin"))
        response = self.client.get(reverse("manage_home"))
        self.assertContains(response, "Publish")
        self.assertContains(response, "report")

    def test_running_again_adds_no_second_copy(self):
        run()
        def counts():
            return [m.objects.count() for m in (
                User, CulturalStory, ForumTopic, LiveSession, Note, SavedItem, Certificate,
                Message, Event, Lesson, MediaItem, Report, Membership, Suggestion)]
        before = counts()
        run()
        self.assertEqual(counts(), before)

    def test_remove_takes_it_all_away_again(self):
        call_command("seed_content", verbosity=0)
        real = User.objects.create_user("keza", "keza@example.com", "a-long-test-pass-9")
        story = CulturalStory.objects.create(user=real, title="Mine", content="My own story here.")
        lessons, items, events = (Lesson.objects.count(), MediaItem.objects.count(),
                                  Event.objects.count())
        run()
        run("--remove")
        self.assertEqual(list(User.objects.values_list("username", flat=True)), ["keza"])
        self.assertEqual(list(CulturalStory.objects.all()), [story])
        self.assertEqual(
            (Lesson.objects.count(), MediaItem.objects.count(), Event.objects.count()),
            (lessons, items, events))

    def test_an_account_of_yours_with_the_same_name_is_left_alone(self):
        User.objects.create_user("demo_teacher", "me@example.com", "a-long-test-pass-9")
        with self.assertRaises(CommandError):
            run()
        with self.assertRaises(CommandError):
            run("--remove")
        self.assertTrue(User.objects.get(username="demo_teacher")
                        .check_password("a-long-test-pass-9"))
