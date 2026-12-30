"""Only an admin sees the list of members."""
from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from portal.models import Membership
from security.testing import login_verified


class MemberListTests(TestCase):
    def setUp(self):
        call_command("setup_roles", verbosity=0)
        User.objects.create_user("hidden_person")

    def sign_in(self, name, group=None, role="student", owner=False):
        user = User.objects.create_user(name, is_staff=bool(group) or owner, is_superuser=owner)
        if group:
            user.groups.add(Group.objects.get(name=group))
        elif not owner:
            Membership.objects.create(user=user, role=role)
        if user.is_staff:
            login_verified(self.client, user)
        else:
            self.client.force_login(user)

    def others(self):
        yield "student", dict()
        yield "agent", dict(role="agent")
        yield "shareholder", dict(role="shareholder")
        yield "teacher", dict(group="Teacher")

    def test_only_an_admin_opens_the_list(self):
        for name, how in self.others():
            with self.subTest(who=name):
                self.sign_in(name, **how)
                self.assertEqual(self.client.get(reverse("member_list")).status_code, 403)
        for name, how in [("admin", dict(group="Content admin")), ("owner", dict(owner=True))]:
            with self.subTest(who=name):
                self.sign_in(name, **how)
                self.assertContains(self.client.get(reverse("member_list")), "hidden_person")

    def test_nobody_else_is_offered_the_list_or_finds_members_by_searching(self):
        for name, how in self.others():
            with self.subTest(who=name):
                self.sign_in(name, **how)
                for address in [reverse("home"), reverse("inbox"),
                                reverse("search") + "?q=hidden"]:
                    page = self.client.get(address, follow=True)
                    self.assertNotContains(page, f'href="{reverse("member_list")}"')
                    self.assertNotContains(page, "hidden_person")

    def test_an_admin_finds_members(self):
        self.sign_in("admin", group="Content admin")
        self.assertContains(self.client.get(reverse("search") + "?q=hidden"), "hidden_person")
        self.assertContains(self.client.get(reverse("home")), f'href="{reverse("member_list")}"')

    def test_top_learners_stays_open_to_everyone_who_logs_in(self):
        self.sign_in("student")
        self.assertEqual(self.client.get(reverse("leaderboard")).status_code, 200)
