"""What agents and shareholders get for what they bring."""
import csv
import io

from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from portal.models import Membership, Suggestion
from security.testing import PASSWORD, login_verified


class Base(TestCase):
    def setUp(self):
        call_command("setup_roles", verbosity=0)

    def sign_in(self, name, role="student", group=None):
        user, created = User.objects.get_or_create(username=name, defaults={"is_staff": bool(group)})
        if created and group:
            user.groups.add(Group.objects.get(name=group))
        if created and not group:
            Membership.objects.create(user=user, role=role)
        if user.is_staff:
            login_verified(self.client, user)
        else:
            self.client.force_login(user)
        return user


class InviteTests(Base):
    def join(self, name, address):
        self.client.logout()
        self.client.post(address, {
            "username": name, "email": f"{name}@example.com", "password1": PASSWORD,
            "password2": PASSWORD, "consent": "on", "role": "student"})
        return User.objects.get(username=name)

    def invite_page(self):
        self.sign_in("aline", role="agent")
        return self.client.get(reverse("agent_invite"))

    def test_an_agent_has_a_link_of_their_own(self):
        page = self.invite_page()
        code = Membership.objects.get(user__username="aline").invite_code
        self.assertTrue(code)
        self.assertContains(page, f"{reverse('signup')}?agent={code}")

    def test_people_who_join_with_it_are_counted_without_names(self):
        link = self.invite_page().context["link"]
        newcomer = self.join("newcomer", link)
        self.assertEqual(newcomer.membership.invited_by.username, "aline")
        page = self.invite_page()
        self.assertEqual(page.context["joined"], 0, "not before the email is confirmed")
        User.objects.filter(pk=newcomer.pk).update(is_active=True)
        page = self.invite_page()
        self.assertEqual(page.context["joined"], 1)
        self.assertNotContains(page, "newcomer")

    def test_a_wrong_code_still_lets_people_join(self):
        user = self.join("keza", reverse("signup") + "?agent=nonsense")
        self.assertIsNone(user.membership.invited_by)

    def test_only_agents_have_the_page(self):
        self.sign_in("sara")
        self.assertEqual(self.client.get(reverse("agent_invite")).status_code, 403)


class ShareholderTests(Base):
    def test_numbers_without_names(self):
        User.objects.create_user("very_private_name", "private@example.com")
        self.sign_in("sam", role="shareholder")
        page = self.client.get(reverse("site_numbers"))
        self.assertContains(page, "Students")
        self.assertNotContains(page, "very_private_name")
        self.assertNotContains(page, "private@example.com")
        self.assertEqual(dict(page.context["numbers"])["People with an account"], 2)

    def test_the_report_is_a_file_with_the_same_numbers(self):
        self.sign_in("sam", role="shareholder")
        response = self.client.get(reverse("site_report"))
        self.assertIn("attachment", response["Content-Disposition"])
        rows = dict(list(csv.reader(io.StringIO(response.content.decode())))[1:])
        self.assertEqual(rows["Shareholders"], "1")
        self.assertNotIn("sam", response.content.decode())

    def test_admins_may_look_but_students_agents_and_teachers_may_not(self):
        for name, how, expected in [
                ("sara", {}, 403), ("aline", {"role": "agent"}, 403),
                ("tom", {"group": "Teacher"}, 403), ("anne", {"group": "Content admin"}, 200)]:
            with self.subTest(who=name):
                self.sign_in(name, **how)
                self.assertEqual(self.client.get(reverse("site_numbers")).status_code, expected)
                self.assertEqual(self.client.get(reverse("site_report")).status_code, expected)

    def test_a_suggestion_reaches_the_admin(self):
        self.sign_in("sam", role="shareholder")
        self.client.post(reverse("suggestions"), {"text": "Add more videos of drums."})
        self.assertContains(self.client.get(reverse("suggestions")), "Add more videos")
        self.sign_in("anne", group="Content admin")
        self.assertContains(self.client.get(reverse("manage_suggestions")), "Add more videos")
        self.assertContains(self.client.get(reverse("manage_suggestions")), "sam")

    def test_only_shareholders_send_and_only_admins_read(self):
        for name, how in [("sara", {}), ("tom", {"group": "Teacher"})]:
            with self.subTest(who=name):
                self.sign_in(name, **how)
                self.assertEqual(self.client.post(
                    reverse("suggestions"), {"text": "Hello there"}).status_code, 403)
                self.assertEqual(
                    self.client.get(reverse("manage_suggestions")).status_code, 403)
        self.assertFalse(Suggestion.objects.exists())


class PortalMenuTests(Base):
    def side(self, address):
        html = self.client.get(address).content.decode()
        return html.split('<nav class="side"')[1].split("</nav>")[0]

    def test_each_role_sees_its_own_group(self):
        for name, role, shown, hidden in [
                ("sara", "student", [], ["agent_invite", "site_numbers", "my_stories"]),
                ("aline", "agent", ["agent_invite", "agent_picture", "my_story_create",
                                    "event_create", "my_stories"], ["site_numbers"]),
                ("sam", "shareholder", ["site_numbers", "suggestions"], ["agent_invite"])]:
            self.sign_in(name, role=role)
            side = self.side(reverse("dashboard"))
            for link in shown:
                with self.subTest(who=name, shown=link):
                    self.assertIn(f'href="{reverse(link)}"', side)
            for link in hidden:
                with self.subTest(who=name, hidden=link):
                    self.assertNotIn(f'href="{reverse(link)}"', side)
