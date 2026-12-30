"""Everyone has a role. Choosing a powerful one is only a request until the owner agrees."""
from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from portal.access import role_of
from portal.models import Membership
from security.testing import PASSWORD, login_verified

# Admin is not asked for: it needs the secret code (see tests_admin_code).
ASKABLE = ["teacher", "agent", "shareholder"]


def join(client, username, role, address=None):
    """Sign up through the real form and confirm the account."""
    client.post(address or reverse("signup"), {
        "username": username, "email": f"{username}@example.com",
        "password1": PASSWORD, "password2": PASSWORD, "consent": "on", "role": role,
    })
    user = User.objects.get(username=username)
    user.is_active = True
    user.save()
    return user


def owner_of(client):
    owner = User.objects.create_superuser("boss", "boss@example.com", PASSWORD)
    login_verified(client, owner)
    return owner


class SignUpRoleTests(TestCase):
    def test_the_join_form_asks_who_you_are(self):
        response = self.client.get(reverse("signup"))
        self.assertEqual([value for value, _ in response.context["form"]["role"].field.choices],
                         ["student", "teacher", "agent", "shareholder", "admin"])

    def test_a_role_must_be_chosen(self):
        self.client.post(reverse("signup"), {
            "username": "keza", "email": "keza@example.com",
            "password1": PASSWORD, "password2": PASSWORD, "consent": "on"})
        self.assertFalse(User.objects.filter(username="keza").exists())

    def test_the_form_never_gives_power(self):
        for role in ASKABLE:
            with self.subTest(role=role):
                user = join(self.client, f"new_{role}", role)
                self.assertFalse(user.is_staff)
                self.assertFalse(user.is_superuser)
                self.assertFalse(user.groups.exists())
                self.assertEqual(role_of(user), "Student")
                self.assertEqual(user.membership.wanted, role)

    def test_a_student_has_nothing_to_wait_for(self):
        user = join(self.client, "keza", "student")
        self.assertEqual((user.membership.role, user.membership.wanted), ("student", ""))


class ApprovalTests(TestCase):
    def setUp(self):
        call_command("setup_roles", verbosity=0)

    def decide(self, person, what, password=PASSWORD):
        return self.client.post(reverse("manage_user", args=[person.pk]),
                                {"do": what, "password": password})

    def asker(self, role):
        person = join(self.client, f"new_{role}", role)
        owner_of(self.client)
        return person

    def test_the_owner_can_make_the_person_a_teacher(self):
        person = self.asker("teacher")
        self.decide(person, "approve")
        person = User.objects.get(pk=person.pk)
        self.assertTrue(person.is_staff)
        self.assertEqual([g.name for g in person.groups.all()], ["Teacher"])
        self.assertEqual((role_of(person), person.membership.wanted), ("Teacher", ""))

    def test_each_request_gives_the_matching_role(self):
        for role, staff, name in [("teacher", True, "Teacher"), ("agent", False, "Agent"),
                                  ("shareholder", False, "Shareholder")]:
            with self.subTest(role=role):
                self.client.logout()
                person = join(self.client, f"new_{role}", role)
                owner, _ = User.objects.get_or_create(
                    username="boss", defaults={"is_superuser": True, "is_staff": True})
                owner.set_password(PASSWORD)
                owner.save()
                login_verified(self.client, owner)
                self.decide(person, "approve")
                person = User.objects.get(pk=person.pk)
                self.assertEqual((person.is_staff, role_of(person)), (staff, name))

    def test_approval_asks_for_the_owners_password(self):
        person = self.asker("teacher")
        self.decide(person, "approve", password="wrong-password")
        self.assertFalse(User.objects.get(pk=person.pk).is_staff)

    def test_the_owner_can_say_no(self):
        person = self.asker("teacher")
        self.decide(person, "refuse")
        person = User.objects.get(pk=person.pk)
        self.assertFalse(person.is_staff)
        self.assertEqual(person.membership.wanted, "")

    def test_only_the_owner_decides(self):
        person = join(self.client, "hopeful", "teacher")
        editor = User.objects.create_user("anne", is_staff=True, password=PASSWORD)
        editor.groups.add(Group.objects.get(name="Content admin"))
        login_verified(self.client, editor)
        self.assertEqual(self.decide(person, "approve").status_code, 403)
        self.assertFalse(User.objects.get(pk=person.pk).is_staff)

    def test_the_owner_is_told_that_someone_is_waiting(self):
        self.asker("teacher")
        self.assertContains(self.client.get(reverse("manage_home")), "1 role request")
        waiting = self.client.get(reverse("manage_users") + "?asked=1")
        self.assertEqual([u.username for u in waiting.context["page"]], ["new_teacher"])
        self.assertContains(waiting, "Asks to be: Teacher")

    def test_taking_a_role_away_leaves_a_student(self):
        person = self.asker("agent")
        self.decide(person, "approve")
        self.client.post(reverse("manage_user", args=[person.pk]),
                         {"do": "role", "role": "student", "password": PASSWORD})
        self.assertEqual(role_of(User.objects.get(pk=person.pk)), "Student")


class ExistingMemberTests(TestCase):
    """People who joined before there were roles must choose one."""

    def member(self, name="keza", **extra):
        user = User.objects.create_user(name, **extra)
        self.client.force_login(user)
        return user

    def test_my_portal_first_asks_for_the_role(self):
        self.member()
        self.assertRedirects(self.client.get(reverse("dashboard")), reverse("choose_role"))

    def test_after_choosing_the_portal_opens(self):
        user = self.member()
        self.client.post(reverse("choose_role"), {"role": "student"})
        self.assertEqual(Membership.objects.get(user=user).role, "student")
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)

    def test_asking_for_more_gives_nothing_yet(self):
        user = self.member()
        self.client.post(reverse("choose_role"), {"role": "teacher"})
        user = User.objects.get(pk=user.pk)
        self.assertFalse(user.is_staff)
        self.assertEqual((user.membership.role, user.membership.wanted), ("student", "teacher"))
        self.assertContains(self.client.get(reverse("choose_role")), "waiting for approval")

    def test_an_agent_who_asks_again_stays_an_agent_meanwhile(self):
        user = self.member()
        Membership.objects.create(user=user, role="agent")
        self.client.post(reverse("choose_role"), {"role": "shareholder"})
        self.assertEqual(Membership.objects.get(user=user).role, "agent")

    def test_an_unknown_role_is_refused(self):
        user = self.member()
        self.client.post(reverse("choose_role"), {"role": "owner"})
        self.assertFalse(Membership.objects.filter(user=user).exists())

    def test_staff_are_not_asked(self):
        user = User.objects.create_user("mutesi", is_staff=True)
        login_verified(self.client, user)
        self.assertRedirects(self.client.get(reverse("choose_role")), reverse("manage_home"))
