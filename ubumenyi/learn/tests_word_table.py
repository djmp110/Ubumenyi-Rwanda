"""Ikeshamvugo as a table: the wrong form in one column, the correct one beside it."""
import re
from importlib import import_module

from django.apps import apps
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from security.testing import as_member

from .models import Lesson, Phrase


def rows(html):
    """Each table row as (wrong, correct)."""
    found = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", html, re.S):
        wrong = re.search(r'<td class="not-said"[^>]*>(.*?)</td>', row, re.S)
        right = re.search(r'<td class="said"[^>]*>(.*?)</td>', row, re.S)
        if wrong and right:
            found.append(tuple(
                re.sub(r"<[^>]+>", " ", cell.group(1)).replace("&#x27;", "'").split()
                for cell in (wrong, right)))
    return [(" ".join(wrong), " ".join(right)) for wrong, right in found]


class WordTableTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)

    def setUp(self):
        as_member(self.client)

    def topics(self):
        return Lesson.objects.filter(course__subject="ikeshamvugo")

    def chapter(self, slug):
        return self.topics().get(slug=slug)

    def test_every_topic_has_a_wrong_column_beside_a_correct_column(self):
        html = self.client.get(reverse("ikeshamvugo")).content.decode()
        for lesson in self.topics():
            with self.subTest(topic=lesson.title):
                table = html.split(f'id="{lesson.slug}"')[1].split("</table>")[0]
                head = table.split("</thead>")[0]
                self.assertLess(head.index("Ntibavuga"), head.index("Bavuga</span> (correct)"))
                self.assertTrue(any(not wrong.startswith("—") for wrong, _ in rows(table)))

    def test_each_type_pairs_the_wrong_form_with_the_correct_one(self):
        pairs = {
            "amajwi": ("Inka iravuga", "Inka irabira"),
            "ibyana-n-amatsinda": ("umukumbi w'inka", "ishyo ry'inka"),
            "intaho": ("Inka zirara mu nzu", "Inka zirara mu kiraro"),
            "umwami": ("gupfa", "gutanga"),
        }
        html = self.client.get(reverse("ikeshamvugo")).content.decode()
        for slug, pair in pairs.items():
            with self.subTest(topic=slug):
                table = html.split(f'id="{slug}"')[1].split("</table>")[0]
                self.assertIn(pair, rows(table))

    def test_words_for_people_have_no_wrong_form(self):
        self.assertEqual(Phrase.objects.get(kinyarwanda="abana").instead_of, "")
        self.assertEqual(
            Phrase.objects.get(kinyarwanda="Umuntu ataha mu nzu").instead_of, "")
        html = self.client.get(reverse("ikeshamvugo")).content.decode()
        self.assertIn("No wrong form recorded", html)

    def test_the_topic_chapter_shows_the_same_two_columns(self):
        for slug, pair in [("amajwi", ("Inka iravuga", "Inka irabira")),
                           ("umwami", ("gupfa", "gutanga"))]:
            with self.subTest(topic=slug):
                response = self.client.get(self.chapter(slug).get_absolute_url())
                self.assertIn(pair, rows(response.content.decode()))

    def test_the_offline_copy_shows_the_same_two_columns(self):
        lesson = self.chapter("amajwi")
        response = self.client.get(
            reverse("offline_lesson", args=[lesson.pk]))
        self.assertIn(("Inka iravuga", "Inka irabira"), rows(response.content.decode()))

    def test_other_chapters_keep_their_own_table(self):
        lesson = Lesson.objects.exclude(course__subject="ikeshamvugo") \
            .filter(phrases__isnull=False).first()
        response = self.client.get(lesson.get_absolute_url())
        self.assertNotContains(response, "Ntibavuga")

    def test_a_site_that_already_has_the_words_gets_the_wrong_forms(self):
        migration = import_module("learn.migrations.0005_ikeshamvugo_wrong_forms")
        Phrase.objects.filter(lesson__slug="amajwi").update(instead_of="")
        Phrase.objects.filter(kinyarwanda="Inka irabira").update(instead_of="my own words")
        migration.add_wrong_forms(apps, None)
        self.assertEqual(
            Phrase.objects.get(kinyarwanda="Imbwa iramoka").instead_of, "Imbwa iravuga")
        self.assertEqual(
            Phrase.objects.get(kinyarwanda="Inka irabira").instead_of, "my own words")
