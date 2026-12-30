"""A filled example for every kind of content, for the people who add it."""
from datetime import timedelta

from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from culture.forms import CulturalStoryForm
from culture.models import Country
from learn.starter_content import PROVERBS
from portal.examples import EXAMPLES
from portal.forms import NewCountryForm, ProverbForm, SessionForm, StaffEventForm
from portal.models import Membership
from security.testing import login_verified

ADD_FORMS = {
    "manage_chapter_new": "Chapter", "manage_media_new": "Picture", "manage_session_new": "Live session",
    "manage_event_new": "Event", "manage_proverb_new": "Proverb",
    "manage_country_new": "Country", "my_story_create": "Story", "event_create": "Event",
}


class Base(TestCase):
    def setUp(self):
        call_command("setup_roles", verbosity=0)

    def sign_in(self, group=None, role="student"):
        user = User.objects.create_user(group or role, is_staff=bool(group))
        if group:
            user.groups.add(Group.objects.get(name=group))
            login_verified(self.client, user)
        else:
            Membership.objects.create(user=user, role=role)
            self.client.force_login(user)


class ExamplesPageTests(Base):
    def test_teachers_and_admins_see_an_example_for_every_kind(self):
        for group in ("Teacher", "Content admin"):
            self.sign_in(group)
            page = self.client.get(reverse("manage_examples"))
            for kind in ["Chapter", "Word sound", "Ikeshamvugo word", "Picture", "Video",
                         "Sound", "Book", "Event", "Country", "Proverb", "Story",
                         "Live session"]:
                with self.subTest(group=group, kind=kind):
                    self.assertContains(page, f"<h2>{kind}</h2>", html=True)
            self.assertContains(page, reverse("manage_proverb_new"))

    def test_students_do_not_open_it(self):
        self.sign_in()
        self.assertEqual(self.client.get(reverse("manage_examples")).status_code, 403)

    def test_each_add_form_offers_its_example(self):
        self.sign_in("Teacher")
        for name, kind in ADD_FORMS.items():
            with self.subTest(form=name):
                self.assertContains(self.client.get(reverse(name)), f"See an example: {kind}")

    def test_a_form_with_several_kinds_keeps_one_closed_box(self):
        self.sign_in("Teacher")
        page = self.client.get(reverse("manage_media_new"))
        self.assertContains(page, "<details class=\"example\">", count=1)
        self.assertContains(page, "See an example: Picture, Video, Sound, Book")

    def test_an_agent_sees_examples_too(self):
        self.sign_in(role="agent")
        for name, kind in [("agent_picture", "Picture"), ("my_story_create", "Story"),
                           ("event_create", "Event")]:
            with self.subTest(form=name):
                self.assertContains(self.client.get(reverse(name)), f"See an example: {kind}")


class ExamplesAreRightTests(Base):
    """An example that the form refuses would teach the wrong thing."""

    def filled(self, kind):
        return {field: value for field, _, value in EXAMPLES[kind]["fields"] if field}

    def test_the_forms_accept_the_examples(self):
        soon = (timezone.localtime() + timedelta(days=30)).strftime("%Y-%m-%dT%H:%M")
        for kind, form, extra in [
                ("proverb", ProverbForm, {}),
                ("country", NewCountryForm, {"region": "east"}),
                ("event", StaffEventForm, {"starts_at": soon, "country": ""}),
                ("session", SessionForm, {"starts_at": soon}),
                ("story", CulturalStoryForm, {"category": "tradition", "country": ""})]:
            with self.subTest(kind=kind):
                checked = form(self.filled(kind) | extra)
                self.assertTrue(checked.is_valid(), checked.errors)

    def test_the_new_examples_are_not_already_on_the_site(self):
        self.assertNotIn(self.filled("proverb")["text"], [p[0] for p in PROVERBS])
        self.assertNotIn(self.filled("country")["name"],
                         Country.objects.values_list("name", flat=True))
