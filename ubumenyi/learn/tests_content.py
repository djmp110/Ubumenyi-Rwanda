"""The starter content: Rwanda first, its neighbours, and an example of every kind."""
import io

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from culture.models import Country, Event, MediaItem
from learn.models import Course, Lesson, Pillar
from learn.quiz import build_questions
from security.uploads import validate_audio, validate_pdf, validate_picture, validate_video
from security.testing import login_verified, as_member

REGION = ["rwanda", "burundi", "uganda", "tanzania", "dr-congo", "kenya"]


class CultureContentTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_content", verbosity=0)

    def test_rwandas_neighbours_each_have_a_chapter_with_a_picture_and_a_quiz(self):
        chapters = Lesson.objects.published().filter(course__slug="neighbours-of-rwanda")
        self.assertEqual(sorted(c.country.slug for c in chapters), sorted(REGION[1:]))
        for chapter in chapters:
            self.assertTrue(chapter.picture, chapter.title)
            self.assertGreaterEqual(len(build_questions(chapter)), 3, chapter.title)

    def test_the_neighbours_do_not_change_what_a_certificate_asks_for(self):
        self.assertIsNone(Course.objects.get(slug="neighbours-of-rwanda").pillar)

    def test_every_pillar_chapter_and_pillar_has_a_picture(self):
        for chapter in Lesson.objects.published().filter(course__pillar__isnull=False,
                                                         course__subject="culture"):
            self.assertTrue(chapter.picture, chapter.slug)
        for pillar in Pillar.objects.all():
            self.assertTrue(pillar.picture, pillar.slug)

    def test_there_are_chapters_with_a_video_a_sound_and_a_book(self):
        for field in ("video", "audio", "book"):
            self.assertTrue(Lesson.objects.published().exclude(**{field: ""}).exists(), field)

    def test_the_library_has_every_kind_and_something_for_each_country(self):
        published = MediaItem.objects.published()
        for kind, _ in MediaItem.KINDS:
            self.assertTrue(published.filter(kind=kind).exists(), kind)
        for slug in REGION:
            self.assertTrue(published.filter(country__slug=slug).exists(), slug)

    def test_every_sample_file_is_what_its_name_says(self):
        checks = {"picture": validate_picture, "video": validate_video,
                  "audio": validate_audio, "book": validate_pdf}
        for item in MediaItem.objects.all():
            item.file.open("rb")
            item.file._committed = False  # make the checker read it again
            checks[item.kind](item.file)
            item.file.close()
            self.assertTrue(item.credit, item.title)
            self.assertTrue(item.thumbnail, item.title)

    def test_computer_made_sounds_say_that_they_are(self):
        for item in MediaItem.objects.filter(kind__in=["audio", "video"]):
            self.assertIn("computer", item.credit.lower(), item.title)

    def test_countries_and_events_have_pictures(self):
        for slug in REGION:
            self.assertTrue(Country.objects.get(slug=slug).picture, slug)
        self.assertTrue(Event.objects.exists())
        for event in Event.objects.all():
            self.assertTrue(event.picture, event.title)
        kwibuka = Event.objects.get(title__startswith="Kwibuka")
        self.assertEqual((kwibuka.starts_at.month, kwibuka.starts_at.day), (4, 7))

    def test_loading_again_adds_nothing_and_keeps_your_changes(self):
        item = MediaItem.objects.get(title="Ingoma drums")
        item.description = "My own words."
        item.save()
        country = Country.objects.get(slug="rwanda")
        name_before = country.picture.name
        counts = [MediaItem.objects.count(), Lesson.objects.count(), Event.objects.count()]
        call_command("seed_content", verbosity=0)
        self.assertEqual(
            [MediaItem.objects.count(), Lesson.objects.count(), Event.objects.count()], counts)
        item.refresh_from_db()
        self.assertEqual(item.description, "My own words.")
        country.refresh_from_db()
        self.assertEqual(country.picture.name, name_before)

    def test_a_country_page_shows_its_chapter_and_library(self):
        as_member(self.client)
        response = self.client.get(Country.objects.get(slug="burundi").get_absolute_url())
        self.assertContains(response, reverse("lesson_detail",
                                              args=["neighbours-of-rwanda", "burundi"]))
        self.assertContains(response, "Royal drummers of Burundi")
        self.assertContains(response, "<img")

    def test_chapter_and_event_pages_show_their_pictures(self):
        as_member(self.client)
        chapter = Lesson.objects.get(course__slug="arts-of-rwanda", slug="drums")
        response = self.client.get(chapter.get_absolute_url())
        self.assertContains(response, chapter.picture.url)
        self.assertContains(response, "<video")
        event = Event.objects.first()
        self.assertContains(self.client.get(event.get_absolute_url()), event.picture.url)

    def test_the_home_page_puts_culture_and_its_examples_first(self):
        as_member(self.client)
        response = self.client.get("/")
        html = response.content.decode()
        self.assertContains(response, "<video")
        for slug in REGION:
            self.assertContains(response, Country.objects.get(slug=slug).get_absolute_url())
        self.assertContains(response, reverse("library"))
        self.assertLess(html.index("home-watch"), html.index("home-words"))

    def test_a_teacher_can_add_an_event_with_a_picture(self):
        photo = io.BytesIO()
        Image.new("RGB", (40, 30), "green").save(photo, "JPEG")
        login_verified(self.client, User.objects.create_user(
            "keza", "keza@example.com", "a-long-test-pass-9", is_staff=True))
        self.assertContains(self.client.get(reverse("event_create")), 'enctype="multipart/form-data"')
        self.client.post(reverse("event_create"), {
            "title": "Dance night", "location": "Huye", "description": "Come.",
            "starts_at": "2030-05-01T18:00",
            "picture": SimpleUploadedFile("dance.jpg", photo.getvalue(), "image/jpeg"),
        })
        self.assertTrue(Event.objects.get(title="Dance night").picture)

    def test_the_offline_copy_shows_the_chapter_picture(self):
        as_member(self.client)
        chapter = Lesson.objects.get(course__slug="arts-of-rwanda", slug="drums")
        self.assertContains(self.client.get(reverse("offline_lesson", args=[chapter.pk])),
                            chapter.picture.url)
        self.assertContains(self.client.get(chapter.get_absolute_url()),
                            f'data-picture="{chapter.picture.url}"')
