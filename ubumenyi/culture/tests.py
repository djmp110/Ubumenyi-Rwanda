from datetime import timedelta
from io import BytesIO

from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from security.testing import as_member, login_verified

from .models import (
    Country, CulturalProfile, CulturalStory, Event, Proverb, Tag,
    story_image_path,
)

PASSWORD = "a-long-test-pass-9"


def make_user(name, **extra):
    return User.objects.create_user(username=name, password=PASSWORD, **extra)


def make_story(user, title="The tortoise and the drum",
               content="A long enough story about a tortoise and a drum.", **extra):
    return CulturalStory.objects.create(user=user, title=title, content=content, **extra)


def teach(client, user):
    """Make them a teacher and log them in: teachers may add content."""
    user.is_staff = True
    user.save()
    login_verified(client, user)


class OriginalProblemTests(TestCase):
    def test_member_stories_keeps_the_visitor_as_the_template_user(self):
        viewer = as_member(self.client)
        owner = make_user("aline")
        response = self.client.get(reverse("member_stories", args=[owner.pk]))
        self.assertEqual(response.context["user"], viewer)
        self.assertEqual(response.context["member"], owner)

    def test_role_names_use_the_right_kinyarwanda_words(self):
        labels = dict(CulturalProfile.ROLE_CHOICES)
        self.assertIn("Umubarankuru", labels["storyteller"])
        self.assertIn("Umubyinnyi", labels["dancer"])
        self.assertIn("Umuririmbyi", labels["singer"])

    def test_upload_path_ignores_path_characters_in_title(self):
        user = make_user("aline")
        story = CulturalStory(user=user, title="../../etc/passwd")
        path = story_image_path(story, "photo.PNG")
        self.assertTrue(path.startswith("stories/images/"))
        self.assertNotIn("..", path)
        self.assertTrue(path.endswith(".png"))


class AccountTests(TestCase):
    def test_signup_creates_account_and_profile(self):
        response = self.client.post(reverse("signup"), {
            "username": "keza", "email": "keza@example.com",
            "password1": PASSWORD, "password2": PASSWORD, "consent": "on", "role": "student",
        })
        self.assertRedirects(response, reverse("signup_done"))
        self.assertTrue(CulturalProfile.objects.filter(user__username="keza").exists())

    def test_logout_needs_a_form_post(self):
        make_user("keza")
        self.client.login(username="keza", password=PASSWORD)
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        self.client.post(reverse("logout"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_password_reset_sends_an_email(self):
        make_user("keza", email="keza@example.com")
        response = self.client.post(reverse("password_reset"), {"email": "keza@example.com"})
        self.assertRedirects(response, reverse("password_reset_done"))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("/password-reset/", mail.outbox[0].body)

    def test_members_page_does_not_show_email_addresses(self):
        owner = User.objects.create_superuser("boss", "boss@example.com", PASSWORD)
        login_verified(self.client, owner)
        make_user("keza", email="keza-private@example.com")
        response = self.client.get(reverse("member_list"))
        self.assertNotContains(response, "keza-private@example.com")


class StoryListTests(TestCase):
    def setUp(self):
        self.author = make_user("aline")

    def titles(self, response):
        return [s.title for s in response.context["page"].object_list]

    def test_search_matches_title_or_content(self):
        as_member(self.client)
        make_story(self.author, title="Drum song")
        make_story(self.author, title="Basket making", content="How agaseke baskets are woven by hand.")
        response = self.client.get(reverse("story_list"), {"q": "agaseke"})
        self.assertEqual(self.titles(response), ["Basket making"])

    def test_filter_by_category_country_and_tag(self):
        as_member(self.client)
        rwanda = Country.objects.create(name="Rwanda", slug="rwanda", region="east")
        match = make_story(self.author, title="Match", category="proverb", country=rwanda)
        match.tags.add(Tag.objects.create(name="wisdom", slug="wisdom"))
        make_story(self.author, title="Other")
        for params in ({"category": "proverb"}, {"country": "rwanda"}, {"tag": "wisdom"}):
            response = self.client.get(reverse("story_list"), params)
            self.assertEqual(self.titles(response), ["Match"], params)

    def test_list_is_split_into_pages_of_nine(self):
        as_member(self.client)
        for number in range(11):
            make_story(self.author, title=f"Story {number}")
        first = self.client.get(reverse("story_list"))
        second = self.client.get(reverse("story_list"), {"page": 2})
        self.assertEqual(len(first.context["page"].object_list), 9)
        self.assertEqual(len(second.context["page"].object_list), 2)

    def test_hidden_story_is_left_out_for_other_people(self):
        as_member(self.client)
        make_story(self.author, title="Hidden one", is_hidden=True)
        response = self.client.get(reverse("story_list"))
        self.assertEqual(self.titles(response), [])


class StoryPageTests(TestCase):
    def setUp(self):
        self.author = make_user("aline")

    def test_hidden_story_opens_only_for_author_and_moderators(self):
        as_member(self.client)
        story = make_story(self.author, is_hidden=True)
        url = reverse("story_detail", args=[story.pk])
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.author)
        self.assertEqual(self.client.get(url).status_code, 200)
        login_verified(self.client, make_user("boss", is_staff=True, is_superuser=True))
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_opening_a_story_counts_one_view_per_visit(self):
        as_member(self.client)
        story = make_story(self.author)
        url = reverse("story_detail", args=[story.pk])
        self.client.get(url)
        self.client.get(url)
        story.refresh_from_db()
        self.assertEqual(story.views, 1)

    def test_new_story_saves_tags_and_country(self):
        kenya = Country.objects.create(name="Kenya", slug="kenya", region="east")
        teach(self.client, self.author)
        self.client.post(reverse("my_story_create"), {
            "title": "Market day", "content": "A story about the Saturday market in town.",
            "category": "tradition", "country": kenya.pk, "tags": "Market, family, market",
        })
        story = CulturalStory.objects.get(title="Market day")
        self.assertEqual(story.country, kenya)
        self.assertEqual(sorted(t.name for t in story.tags.all()), ["family", "market"])

    def test_someone_else_cannot_edit_or_delete_a_story(self):
        story = make_story(self.author)
        self.client.force_login(make_user("other"))
        self.client.post(reverse("story_delete", args=[story.pk]))
        self.client.post(reverse("story_update", args=[story.pk]), {
            "title": "Changed", "content": "Changed content that is long enough.",
            "category": "song",
        })
        story.refresh_from_db()
        self.assertEqual(story.title, "The tortoise and the drum")


class HomeTests(TestCase):
    def test_greeting_follows_the_time_of_day(self):
        from .services import greeting_for
        self.assertEqual(greeting_for(8)["word"], "Mwaramutse")
        self.assertEqual(greeting_for(12)["word"], "Mwiriwe")
        self.assertEqual(greeting_for(21)["word"], "Mwiriwe")

    def test_proverb_of_the_day_changes_by_date(self):
        from .services import proverb_of_the_day
        Proverb.objects.create(text="Umugani umwe", translation="One")
        Proverb.objects.create(text="Umugani wa kabiri", translation="Two")
        today = timezone.localdate()
        self.assertEqual(proverb_of_the_day(today), proverb_of_the_day(today))
        self.assertNotEqual(proverb_of_the_day(today), proverb_of_the_day(today + timedelta(days=1)))

    def test_no_proverbs_yet_is_fine(self):
        from .services import proverb_of_the_day
        self.assertIsNone(proverb_of_the_day(timezone.localdate()))
        self.assertEqual(self.client.get(reverse("home")).status_code, 200)

    def test_home_lists_courses_in_study_order(self):
        as_member(self.client)
        from learn.models import Course
        # Alphabetical order is deliberately the opposite of study order.
        Course.objects.create(title="Apples", slug="apples", order=2)
        Course.objects.create(title="Zebras", slug="zebras", order=1)
        response = self.client.get(reverse("home"))
        self.assertEqual([c.title for c in response.context["courses"]], ["Zebras", "Apples"])

    def test_home_shows_stories_from_followed_members(self):
        from community.models import Follow
        reader, followed, stranger = make_user("reader"), make_user("followed"), make_user("stranger")
        make_story(followed, title="From a friend")
        make_story(stranger, title="From a stranger")
        Follow.objects.create(follower=reader, following=followed)
        self.client.force_login(reader)
        response = self.client.get(reverse("home"))
        self.assertEqual([s.title for s in response.context["following_stories"]], ["From a friend"])


class AfricaEventSearchTests(TestCase):
    def setUp(self):
        self.user = make_user("aline")
        self.ghana = Country.objects.create(
            name="Ghana", slug="ghana", region="west", summary="Home of kente cloth.")

    def test_country_page_lists_its_stories(self):
        as_member(self.client)
        make_story(self.user, title="Kente colours", country=self.ghana)
        response = self.client.get(reverse("country_detail", args=["ghana"]))
        self.assertContains(response, "Kente colours")

    def test_events_page_shows_only_upcoming_events(self):
        as_member(self.client)
        now = timezone.now()
        Event.objects.create(title="Past fair", starts_at=now - timedelta(days=3),
                             location="Huye", created_by=self.user)
        Event.objects.create(title="Coming fair", starts_at=now + timedelta(days=3),
                             location="Kigali", created_by=self.user)
        response = self.client.get(reverse("event_list"))
        self.assertContains(response, "Coming fair")
        self.assertNotContains(response, "Past fair")

    def test_a_teacher_can_add_an_event_and_mark_interest(self):
        teach(self.client, self.user)
        start = (timezone.localtime() + timedelta(days=5)).strftime("%Y-%m-%dT%H:%M")
        self.client.post(reverse("event_create"), {
            "title": "Dance night", "description": "Intore practice.",
            "location": "Kigali", "starts_at": start,
        })
        event = Event.objects.get(title="Dance night")
        self.client.post(reverse("event_interest", args=[event.pk]))
        self.assertEqual(event.interested.count(), 1)
        self.client.post(reverse("event_interest", args=[event.pk]))
        self.assertEqual(event.interested.count(), 0)

    def test_search_finds_stories_members_and_countries(self):
        # members are found only by an admin
        login_verified(self.client, User.objects.create_superuser(
            "boss", "boss@example.com", PASSWORD))
        make_story(self.user, title="Kente colours")
        response = self.client.get(reverse("search"), {"q": "kente"})
        self.assertContains(response, "Kente colours")
        self.assertContains(response, reverse("country_detail", args=["ghana"]))
        response = self.client.get(reverse("search"), {"q": "alin"})
        self.assertContains(response, reverse("profile_detail", args=[self.user.cultural_profile.pk]))
