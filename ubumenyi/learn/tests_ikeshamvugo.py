"""Ikeshamvugo: the special, respectful words of Kinyarwanda."""
from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from security.testing import as_member, login_verified

from .models import Course, Lesson, Phrase
from .quiz import build_questions


class IkeshamvugoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)

    def setUp(self):
        as_member(self.client)

    def page(self):
        return self.client.get(reverse("ikeshamvugo"))

    def test_the_section_shows_what_not_to_say_and_what_to_say(self):
        response = self.page()
        self.assertContains(response, "Ntibavuga")
        self.assertContains(response, "Bavuga")
        self.assertContains(response, "gupfa")
        self.assertContains(response, "gutanga")

    def test_it_covers_the_usual_topics(self):
        response = self.page()
        for title in ["Umwami", "Ingoma", "Amata n&#x27;inka", "Ibikoresho", "Amajwi",
                      "Ibyana n&#x27;amatsinda", "Intaho"]:
            with self.subTest(topic=title):
                self.assertContains(response, title)

    def section_of(self, address):
        html = self.client.get(address).content.decode()
        self.assertIn('id="ikeshamvugo"', html)
        return html.split('id="ikeshamvugo"')[1].split("</section>")[0]

    def test_it_is_a_section_of_the_learn_page_with_every_topic(self):
        section = self.section_of(reverse("learn_home"))
        topics = Lesson.objects.published().filter(course__subject="ikeshamvugo")
        self.assertEqual(len(topics), 7)
        for lesson in topics:
            with self.subTest(topic=lesson.title):
                self.assertIn(f'href="{reverse("ikeshamvugo")}#{lesson.slug}"', section)

    def test_it_is_not_a_tab_of_the_menu(self):
        html = self.client.get(reverse("home")).content.decode()
        menu = html.split('id="menu"')[1].split("</nav>")[0]
        self.assertNotIn(reverse("ikeshamvugo"), menu)

    def test_the_word_page_leads_back_to_learn(self):
        content = self.page().content.decode().split("<main")[1]
        self.assertIn(f'href="{reverse("learn_home")}#ikeshamvugo"', content)

    def test_the_language_page_keeps_it_apart_from_the_other_chapters(self):
        address = Course.objects.get(subject="ikeshamvugo").pillar.get_absolute_url()
        html = self.client.get(address).content.decode()
        chapters = html.split('id="ikeshamvugo"')[0]
        word = Lesson.objects.filter(course__subject="ikeshamvugo").first()
        self.assertNotIn(word.get_absolute_url(), chapters)
        self.assertIn(word.get_absolute_url(), self.section_of(address))

    def test_the_course_address_is_the_section(self):
        course = Course.objects.get(subject="ikeshamvugo")
        self.assertEqual(course.get_absolute_url(), reverse("ikeshamvugo"))

    def test_a_topic_chapter_shows_the_word_it_replaces(self):
        word = Phrase.objects.get(kinyarwanda="gutanga", instead_of="gupfa")
        self.assertContains(self.client.get(word.lesson.get_absolute_url()), "gupfa")

    def test_the_quiz_asks_what_to_say_instead(self):
        lesson = Phrase.objects.get(kinyarwanda="gutanga", instead_of="gupfa").lesson
        question = next(q for q in build_questions(lesson) if q["correct"] == "gutanga")
        self.assertIn("instead of", question["prompt"])
        self.assertIn("gupfa", question["prompt"])
        self.assertIn("gutanga", question["choices"])

    def test_the_word_list_finds_the_special_word_from_the_everyday_word(self):
        response = self.client.get(reverse("dictionary"), {"q": "gupfa"})
        self.assertContains(response, "gutanga")

    def test_a_draft_topic_is_hidden_from_members(self):
        Lesson.objects.filter(course__subject="ikeshamvugo").update(status="draft")
        self.assertNotContains(self.page(), "gutanga")

    def test_loading_the_content_again_adds_nothing(self):
        before = Phrase.objects.count()
        call_command("seed_content", verbosity=0)
        self.assertEqual(Phrase.objects.count(), before)

    def test_every_topic_says_where_its_words_come_from(self):
        for lesson in Lesson.objects.filter(course__subject="ikeshamvugo"):
            with self.subTest(topic=lesson.title):
                self.assertIn("http", lesson.sources)

    def test_a_publisher_can_add_a_special_word_in_the_admin_portal(self):
        staff = User.objects.create_user("mutesi", is_staff=True)
        staff.groups.add(Group.objects.get(name="Content admin"))
        login_verified(self.client, staff)
        lesson = Lesson.objects.filter(course__subject="ikeshamvugo").first()
        response = self.client.get(reverse("manage_chapter_edit", args=[lesson.pk]))
        self.assertContains(response, 'name="phrases-0-instead_of"')
