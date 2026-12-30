"""Each role has its own tasks, shown first on its own page."""
import re

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from portal.models import Membership
from portal.roles import set_role
from security.testing import PASSWORD, login_verified


def addresses(*names):
    return [reverse(name) for name in names]


class TaskTests(TestCase):
    def setUp(self):
        call_command("setup_roles", verbosity=0)

    def person(self, role):
        if role == "owner":
            user = User.objects.create_superuser("boss", "boss@example.com", PASSWORD)
        else:
            user = User.objects.create_user(f"my_{role}", password=PASSWORD)
            if role in ("teacher", "admin"):
                set_role(user, role)
            else:
                Membership.objects.create(user=user, role=role)
        login_verified(self.client, user)
        return user

    def tasks(self, role):
        self.person(role)
        home = "manage_home" if role in ("teacher", "admin", "owner") else "dashboard"
        html = self.client.get(reverse(home)).content.decode()
        section = html.split('<section class="tasks"')[1].split("</section>")[0]
        return re.findall(r'href="([^"]+)"', section)

    def check(self, role, *expected):
        links = self.tasks(role)
        self.assertEqual(links, list(expected))
        for link in links:  # nothing is offered that the role may not open
            with self.subTest(role=role, link=link):
                self.assertEqual(self.client.get(link.split("#")[0]).status_code, 200)

    def test_a_student_learns(self):
        self.check("student", *addresses(
            "learn_home", "ikeshamvugo", "library", "live_session_list"))

    def test_a_teacher_makes_lessons(self):
        self.check("teacher", *addresses(
            "manage_chapter_new", "manage_sounds", "manage_media_new", "manage_session_new"))

    def test_an_agent_brings_people_and_news(self):
        self.check("agent", *addresses(
            "agent_invite", "my_story_create", "agent_picture", "event_create"))

    def test_a_shareholder_follows_the_numbers(self):
        self.check("shareholder", *addresses("site_numbers", "site_report", "suggestions"))

    def test_an_admin_checks_what_others_send(self):
        self.check("admin", reverse("manage_home") + "#review",
                   *addresses("manage_reports", "member_list", "manage_suggestions"))

    def test_the_owner_looks_after_accounts(self):
        self.check("owner", reverse("manage_users") + "?asked=1",
                   *addresses("manage_users", "manage_activity"),
                   reverse("manage_home") + "#review")

    def test_a_student_is_offered_the_next_chapter(self):
        call_command("seed_content", verbosity=0)
        links = self.tasks("student")
        self.assertRegex(links[0], r"^/learn/.+/$")

    def test_the_admin_sees_how_much_is_waiting(self):
        from community.models import Report

        reporter = User.objects.create_user("keza")
        Report.objects.create(reporter=reporter, reason="abuse")
        self.person("admin")
        html = self.client.get(reverse("manage_home")).content.decode()
        section = html.split('<section class="tasks"')[1].split("</section>")[0]
        self.assertIn('<span class="count">1</span>', section)
