"""An admin account can only be made by someone who holds the secret admin code."""
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from portal.access import role_of
from security.models import AuditEvent
from security.testing import PASSWORD

CODE = "only-the-holder-knows-7"


def form_data(username, role, **extra):
    return {"username": username, "email": f"{username}@example.com",
            "password1": PASSWORD, "password2": PASSWORD, "consent": "on", "role": role,
            **extra}


@override_settings(ADMIN_CODE=CODE)
class SignUpWithCodeTests(TestCase):
    def setUp(self):
        call_command("setup_roles", verbosity=0)

    def join(self, username="anne", role="admin", **extra):
        return self.client.post(reverse("signup"), form_data(username, role, **extra))

    def test_without_the_code_nobody_joins_as_admin(self):
        response = self.join()
        self.assertContains(response, "The admin code is not right")
        self.assertFalse(User.objects.filter(username="anne").exists())

    def test_a_wrong_code_is_refused_and_recorded(self):
        response = self.join(admin_code="guess-guess-guess")
        self.assertContains(response, "The admin code is not right")
        self.assertFalse(User.objects.filter(username="anne").exists())
        self.assertTrue(AuditEvent.objects.filter(action="admin_code_refused").exists())
        # The page never repeats what was typed, and the record does not keep it.
        self.assertNotContains(response, "guess-guess-guess")
        self.assertFalse(AuditEvent.objects.filter(target__contains="guess-guess").exists())

    def test_the_right_code_makes_an_admin(self):
        response = self.join(admin_code=CODE)
        self.assertRedirects(response, reverse("signup_done"))
        user = User.objects.get(username="anne")
        self.assertTrue(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertEqual([g.name for g in user.groups.all()], ["Content admin"])
        self.assertEqual((role_of(user), user.membership.wanted), ("Content admin", ""))
        self.assertFalse(user.is_active)  # the email must still be confirmed
        self.assertTrue(AuditEvent.objects.filter(action="admin_made_with_code").exists())
        user.is_active = True
        user.save()
        self.assertTrue(User.objects.get(pk=user.pk).has_perm("community.change_report"))

    def test_guessing_is_limited(self):
        for number in range(5):
            self.join(f"thief{number}", admin_code=f"wrong-code-number-{number}")
        response = self.join(admin_code=CODE)  # even the right one must now wait
        self.assertContains(response, "Too many wrong codes")
        self.assertFalse(User.objects.filter(username="anne").exists())

    def test_other_roles_need_no_code(self):
        for number, role in enumerate(["student", "teacher", "agent", "shareholder"]):
            with self.subTest(role=role):
                self.join(f"member{number}", role, admin_code="left-over-text")
                user = User.objects.get(username=f"member{number}")
                self.assertFalse(user.is_staff)
        self.assertFalse(AuditEvent.objects.filter(action="admin_code_refused").exists())

    def test_the_form_asks_for_the_code_in_a_hidden_box(self):
        self.assertContains(self.client.get(reverse("signup")),
                            'type="password" name="admin_code"')


class NoCodeTests(TestCase):
    def test_with_no_code_on_the_server_nobody_can_become_admin(self):
        for code in ["", "   "]:
            with self.subTest(code=code), override_settings(ADMIN_CODE=code):
                self.client.post(reverse("signup"), form_data("anne", "admin", admin_code=code))
                self.assertFalse(User.objects.filter(username="anne").exists())

    @override_settings(ADMIN_CODE="1234")
    def test_a_short_code_is_too_easy_to_guess_so_it_does_not_work(self):
        self.client.post(reverse("signup"), form_data("anne", "admin", admin_code="1234"))
        self.assertFalse(User.objects.filter(username="anne").exists())

    @override_settings(ADMIN_CODE="1234")
    def test_the_server_check_warns_about_a_short_code(self):
        from django.core.checks import run_checks

        self.assertIn("security.W001", [problem.id for problem in run_checks()])


@override_settings(ADMIN_CODE=CODE)
class ExistingMemberTests(TestCase):
    def setUp(self):
        call_command("setup_roles", verbosity=0)
        self.user = User.objects.create_user("keza", password=PASSWORD)
        self.client.force_login(self.user)

    def ask(self, role="admin", **extra):
        return self.client.post(reverse("choose_role"), {"role": role, **extra})

    def reload(self):
        return User.objects.get(pk=self.user.pk)

    def test_asking_to_be_admin_needs_the_code(self):
        response = self.ask()
        self.assertContains(response, "The admin code is not right")
        person = self.reload()
        self.assertFalse(person.is_staff)
        self.assertEqual(getattr(getattr(person, "membership", None), "wanted", ""), "")

    def test_the_right_code_makes_the_member_an_admin(self):
        response = self.ask(admin_code=CODE)
        self.assertRedirects(response, reverse("manage_home"), fetch_redirect_response=False)
        person = self.reload()
        self.assertTrue(person.is_staff)
        self.assertEqual(role_of(person), "Content admin")
        # Staff may do nothing until the second login step is set up.
        self.assertRedirects(self.client.get(reverse("manage_home")),
                             f"{reverse('two_factor_setup')}?next=/manage/",
                             fetch_redirect_response=False)

    def test_guessing_is_limited_here_too(self):
        for number in range(5):
            self.ask(admin_code=f"wrong-code-number-{number}")
        self.assertContains(self.ask(admin_code=CODE), "Too many wrong codes")
        self.assertFalse(self.reload().is_staff)

    def test_my_role_page_has_the_code_box(self):
        self.assertContains(self.client.get(reverse("choose_role")),
                            'type="password" name="admin_code"')
