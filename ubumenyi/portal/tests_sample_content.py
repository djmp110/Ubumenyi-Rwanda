"""Every part of the site starts with an example, so nobody meets an empty page."""
from io import StringIO

from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from community.forms import TopicForm
from community.models import Comment, ForumReply, ForumTopic, ItemComment
from culture.forms import CulturalProfileForm
from culture.models import CulturalStory, Event, MediaItem, Proverb
from learn.models import Lesson, LiveSession, Pillar
from portal.examples import EXAMPLES
from portal.forms import SuggestionForm
from portal.models import Membership, Suggestion
from portal.numbers import site_numbers
from security.testing import as_member, login_verified

WHO = "ubumenyi_examples"


def add_examples():
    call_command("seed_examples", verbosity=0, stdout=StringIO())


def everything():
    return [model.objects.count() for model in
            (CulturalStory, ForumTopic, ForumReply, LiveSession, Comment, ItemComment, Suggestion)]


class SampleContentTests(TestCase):
    def setUp(self):
        call_command("seed_content", verbosity=0)
        add_examples()

    def test_every_section_has_something_to_look_at(self):
        self.assertGreaterEqual(CulturalStory.objects.count(), 4)
        self.assertTrue(CulturalStory.objects.filter(video__endswith=".mp4").exists())
        self.assertGreaterEqual(CulturalStory.objects.filter(image__endswith=".jpg").count(), 3)
        for pillar in Pillar.objects.all():
            with self.subTest(path=pillar.slug):
                self.assertTrue(Lesson.objects.published().filter(course__pillar=pillar).exists())
                self.assertTrue(ForumTopic.objects.filter(pillar=pillar, replies__isnull=False).exists())
        self.assertGreaterEqual(LiveSession.objects.count(), 2)
        self.assertTrue(Comment.objects.exists())
        self.assertTrue(ItemComment.objects.filter(media__isnull=False).exists())
        self.assertTrue(ItemComment.objects.filter(lesson__isnull=False).exists())
        self.assertTrue(Suggestion.objects.exists())
        self.assertTrue(Event.objects.exists())
        self.assertTrue(Proverb.objects.exists())
        for kind in ["picture", "video", "audio", "book"]:
            with self.subTest(library=kind):
                self.assertTrue(MediaItem.objects.published().filter(kind=kind).exists())

    def test_a_member_finds_them_on_the_pages(self):
        as_member(self.client)
        for address, words in [("story_list", "Example: "), ("forum_list", "Example: "),
                               ("live_session_list", "Example: "), ("home", "Upcoming live sessions")]:
            with self.subTest(page=address):
                self.assertContains(self.client.get(reverse(address)), words)

    def test_each_example_page_opens(self):
        as_member(self.client)
        things = [*CulturalStory.objects.all(), *ForumTopic.objects.all(), *LiveSession.objects.all()]
        for thing in things:
            with self.subTest(page=thing.get_absolute_url()):
                self.assertEqual(self.client.get(thing.get_absolute_url()).status_code, 200)

    def test_nobody_can_mistake_them_for_a_real_member(self):
        for thing in [*CulturalStory.objects.all(), *ForumTopic.objects.all(),
                      *LiveSession.objects.all()]:
            self.assertTrue(thing.title.startswith("Example: "), thing.title)
        for text in [*Comment.objects.all(), *ItemComment.objects.all(),
                     *ForumReply.objects.all()]:
            self.assertIn("Example", text.body)

    def test_no_one_can_sign_in_as_the_examples_account(self):
        account = User.objects.get(username=WHO)
        self.assertFalse(account.has_usable_password())
        self.assertEqual(account.email, "")
        self.assertFalse(account.is_staff)
        self.assertFalse(account.is_superuser)

    def test_the_account_is_not_counted_as_a_person(self):
        self.assertEqual(dict(site_numbers())["People with an account"], 0)
        self.assertEqual(dict(site_numbers())["Students"], 0)

    def test_the_account_is_not_counted_on_the_admin_overview(self):
        owner = User.objects.create_superuser("boss", "boss@example.com", "a-long-test-pass-9")
        login_verified(self.client, owner)
        tiles = dict(self.client.get(reverse("manage_home")).context["tiles"])
        self.assertEqual(tiles["Users"], 0)

    def test_running_it_again_adds_nothing(self):
        before = everything()
        add_examples()
        self.assertEqual(everything(), before)

    def test_what_you_delete_stays_deleted(self):
        ForumTopic.objects.all().delete()
        add_examples()
        self.assertFalse(ForumTopic.objects.exists())

    def test_deleting_the_account_removes_the_examples_for_good(self):
        User.objects.get(username=WHO).delete()
        self.assertFalse(CulturalStory.objects.exists())
        self.assertFalse(LiveSession.objects.exists())
        add_examples()  # the next deploy
        self.assertFalse(User.objects.filter(username=WHO).exists())
        self.assertFalse(CulturalStory.objects.exists())


class NameTakenTests(TestCase):
    def test_a_real_person_with_that_name_is_left_alone(self):
        call_command("seed_content", verbosity=0)
        User.objects.create_user(WHO, "them@example.com", "a-long-test-pass-9")
        add_examples()
        self.assertFalse(CulturalStory.objects.exists())
        self.assertTrue(User.objects.get(username=WHO).has_usable_password())


class FormExampleTests(TestCase):
    """The add forms that had no example yet."""

    def test_a_new_discussion_shows_one(self):
        as_member(self.client)
        self.assertContains(self.client.get(reverse("forum_new")), "See an example: Discussion")

    def test_the_profile_form_shows_one(self):
        user = as_member(self.client)
        address = reverse("profile_update", args=[user.cultural_profile.pk])
        self.assertContains(self.client.get(address), "See an example: Profile")

    def test_a_shareholder_sees_an_example_suggestion(self):
        user = as_member(self.client)
        Membership.objects.filter(user=user).update(role="shareholder")
        self.assertContains(self.client.get(reverse("suggestions")), "See an example: Suggestion")

    def test_comment_boxes_show_what_to_write(self):
        call_command("seed_content", verbosity=0)
        add_examples()
        as_member(self.client)
        story = CulturalStory.objects.first()
        pages = [MediaItem.objects.published().first().get_absolute_url(),
                 story.get_absolute_url(),
                 ForumTopic.objects.first().get_absolute_url(),
                 Lesson.objects.published().first().get_absolute_url(),
                 reverse("conversation", args=[User.objects.get(username=WHO).pk]),
                 reverse("report_story", args=[story.pk])]
        for page in pages:
            with self.subTest(page=page):
                self.assertContains(self.client.get(page), 'placeholder="For example:')

    def test_the_new_form_examples_are_accepted_by_their_forms(self):
        for kind, form, extra in [("discussion", TopicForm, {}), ("suggestion", SuggestionForm, {}),
                                  ("profile", CulturalProfileForm, {"cultural_role": "learner"})]:
            with self.subTest(kind=kind):
                filled = {name: value for name, _, value in EXAMPLES[kind]["fields"] if name}
                checked = form(filled | extra)
                self.assertTrue(checked.is_valid(), checked.errors)

    def test_the_examples_page_lists_them(self):
        call_command("setup_roles", verbosity=0)
        teacher = User.objects.create_user("teacher", is_staff=True)
        teacher.groups.add(Group.objects.get(name="Teacher"))
        login_verified(self.client, teacher)
        page = self.client.get(reverse("manage_examples"))
        for kind in ["Discussion", "Profile", "Suggestion"]:
            with self.subTest(kind=kind):
                self.assertContains(page, f"<h2>{kind}</h2>", html=True)


class RemovingThemAllTests(TestCase):
    """The way the README says to remove every example."""

    def test_the_owner_deletes_the_account_in_advanced_settings(self):
        call_command("seed_content", verbosity=0)
        add_examples()
        owner = User.objects.create_superuser("boss", "boss@example.com", "a-long-test-pass-9")
        login_verified(self.client, owner)
        account = User.objects.get(username=WHO)
        address = reverse("admin:auth_user_delete", args=[account.pk])
        self.assertEqual(self.client.get(address).status_code, 200)
        self.client.post(address, {"post": "yes"})
        self.assertFalse(User.objects.filter(username=WHO).exists())
        self.assertEqual(everything(), [0] * 7)
