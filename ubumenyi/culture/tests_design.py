"""The pages of the new design: home, the four paths and About."""
import tempfile
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from security.testing import as_member

PATHS = ["language", "history", "arts-and-music", "heritage-and-environment"]


def part(html, name):
    """The HTML of one <section> with this class."""
    return html.split(f'<section class="{name}')[1].split("</section>")[0]


class HomeTests(TestCase):
    def setUp(self):
        call_command("seed_content", verbosity=0)

    def home(self):
        return self.client.get(reverse("home")).content.decode()

    def test_everyone_sees_the_four_paths(self):
        for member in (False, True):
            with self.subTest(member=member):
                if member:
                    as_member(self.client)
                cards = part(self.home(), "paths")
                for slug in PATHS:
                    self.assertIn(reverse("pillar_detail", args=[slug]), cards)
                self.assertIn("Ururimi", cards)

    def test_a_member_sees_one_featured_lesson_for_each_path(self):
        as_member(self.client)
        response = self.client.get(reverse("home"))
        lessons = response.context["featured_lessons"]
        self.assertEqual([lesson.course.pillar.slug for lesson in lessons], PATHS)
        self.assertIn(lessons[0].get_absolute_url(), part(response.content.decode(), "featured"))

    def test_a_visitor_is_invited_to_join(self):
        html = self.home()
        self.assertNotIn('<section class="featured"', html)
        self.assertIn(reverse("signup"), part(html, "cta-band"))

    def test_the_picture_at_the_top_is_the_drawing_until_you_add_a_photo(self):
        self.assertIn("img/hero-drawing.jpg", part(self.home(), "hero"))

    def test_your_own_photo_takes_its_place(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "img").mkdir()
            (Path(folder) / "img" / "hero.jpg").write_bytes(b"\xff\xd8\xff")
            with override_settings(STATICFILES_DIRS=[folder, *settings.STATICFILES_DIRS]):
                for member in (False, True):
                    with self.subTest(member=member):
                        if member:
                            as_member(self.client)
                        hero = part(self.home(), "hero")
                        self.assertIn("img/hero.jpg", hero)
                        self.assertNotIn("hero-drawing", hero)


class AboutTests(TestCase):
    def test_anyone_can_read_about_the_platform(self):
        response = self.client.get(reverse("about"))
        self.assertContains(response, "Our mission")
        self.assertContains(response, "What we teach")
        self.assertContains(response, reverse("signup"))

    def test_every_page_links_to_it_from_the_foot(self):
        html = self.client.get(reverse("privacy")).content.decode()
        self.assertIn(f'href="{reverse("about")}"', html.split("<footer")[1])


class PageTests(TestCase):
    def test_a_path_page_opens_with_its_names(self):
        call_command("seed_content", verbosity=0)
        as_member(self.client)
        html = self.client.get(reverse("pillar_detail", args=["history"])).content.decode()
        top = part(html, "page-hero")
        self.assertIn("History", top)
        self.assertIn("Amateka", top)
