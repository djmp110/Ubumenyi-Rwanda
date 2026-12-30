import random
import re
from datetime import date, timedelta

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from portal.models import Membership
from django.utils import timezone

from .models import (
    Certificate, Course, Lesson, LearnerStats, LessonProgress, LiveSession, Note, Phrase,
    Pillar, Question,
)
from .quiz import build_questions, record_result
from security.testing import as_member


def make_user(name):
    return User.objects.create_user(username=name, password="a-long-test-pass-9")


class Base(TestCase):
    def setUp(self):
        self.course = Course.objects.create(title="Kinyarwanda 1", slug="k1")
        self.lesson = Lesson.objects.create(
            course=self.course, title="Greetings", slug="greetings", status="published")
        for order, (rw, en) in enumerate([
            ("Muraho", "Hello"), ("Mwaramutse", "Good morning"),
            ("Mwiriwe", "Good afternoon"), ("Murakoze", "Thank you"),
        ]):
            Phrase.objects.create(lesson=self.lesson, kinyarwanda=rw, english=en, order=order)

    def url(self, name):
        return reverse(name, args=["k1", "greetings"])

    def answers(self, how_many_right):
        data = {}
        for number, question in enumerate(build_questions(self.lesson)):
            if number < how_many_right:
                data[question["key"]] = question["correct"]
            else:
                data[question["key"]] = next(c for c in question["choices"] if c != question["correct"])
        return data


class QuestionTests(Base):
    def test_every_question_has_one_right_answer_and_no_repeats(self):
        for seed in range(20):
            for question in build_questions(self.lesson, random.Random(seed)):
                self.assertEqual(question["choices"].count(question["correct"]), 1)
                self.assertEqual(len(question["choices"]), len(set(question["choices"])))
                self.assertGreaterEqual(len(question["choices"]), 2)

    def test_words_with_the_same_meaning_are_never_offered_against_each_other(self):
        Phrase.objects.create(lesson=self.lesson, kinyarwanda="Uraho", english="Hello", order=9)
        for seed in range(30):
            for question in build_questions(self.lesson, random.Random(seed)):
                if question["correct"] == "Muraho":
                    self.assertNotIn("Uraho", question["choices"])
                if question["correct"] == "Uraho":
                    self.assertNotIn("Muraho", question["choices"])

    def test_written_questions_are_included(self):
        Question.objects.create(lesson=self.lesson, prompt="Who dances Intore?",
                                correct_answer="A troupe", wrong_answer_1="One person")
        prompts = [q["prompt"] for q in build_questions(self.lesson)]
        self.assertIn("Who dances Intore?", prompts)


class QuizPageTests(Base):
    def test_all_correct_completes_the_lesson_and_gives_points(self):
        user = make_user("learner")
        self.client.force_login(user)
        response = self.client.post(self.url("lesson_quiz"), self.answers(4))
        self.assertEqual(response.context["percent"], 100)
        self.assertIsNotNone(LessonProgress.objects.get(user=user).completed_at)
        self.assertEqual(LearnerStats.objects.get(user=user).points, 18)

    def test_retaking_gives_no_extra_points_for_the_same_answers(self):
        user = make_user("learner")
        self.client.force_login(user)
        self.client.post(self.url("lesson_quiz"), self.answers(4))
        self.client.post(self.url("lesson_quiz"), self.answers(4))
        self.assertEqual(LearnerStats.objects.get(user=user).points, 18)

    def test_improving_adds_only_the_difference(self):
        user = make_user("learner")
        self.client.force_login(user)
        self.client.post(self.url("lesson_quiz"), self.answers(2))
        self.assertIsNone(LessonProgress.objects.get(user=user).completed_at)
        self.assertEqual(LearnerStats.objects.get(user=user).points, 4)
        self.client.post(self.url("lesson_quiz"), self.answers(4))
        self.assertEqual(LearnerStats.objects.get(user=user).points, 18)

    def test_unanswered_questions_count_as_wrong(self):
        as_member(self.client)
        data = self.answers(4)
        only_one = dict(list(data.items())[:1])
        response = self.client.post(self.url("lesson_quiz"), only_one)
        self.assertEqual(response.context["percent"], 25)

    def test_a_visitor_must_log_in_to_take_a_quiz(self):
        response = self.client.post(self.url("lesson_quiz"), self.answers(4))
        self.assertRedirects(response, f"/login/?next={self.url('lesson_quiz')}",
                             fetch_redirect_response=False)
        self.assertEqual(LessonProgress.objects.count(), 0)

    def test_page_does_not_reveal_answers(self):
        html = self.client.get(self.url("lesson_quiz")).content.decode()
        self.assertNotIn('type="hidden" name="answer', html)
        self.assertIsNone(re.search(r"data-correct", html))


class StreakTests(Base):
    def test_streak_grows_on_following_days_and_restarts_after_a_gap(self):
        user = make_user("learner")
        day = date(2026, 1, 10)
        record_result(user, self.lesson, 4, 4, today=day)
        record_result(user, self.lesson, 4, 4, today=day)
        self.assertEqual(LearnerStats.objects.get(user=user).streak, 1)
        record_result(user, self.lesson, 4, 4, today=day + timedelta(days=1))
        self.assertEqual(LearnerStats.objects.get(user=user).streak, 2)
        record_result(user, self.lesson, 4, 4, today=day + timedelta(days=5))
        self.assertEqual(LearnerStats.objects.get(user=user).streak, 1)


class PageTests(Base):
    def test_course_lesson_and_flashcards_show_the_words(self):
        as_member(self.client)
        self.assertContains(self.client.get(reverse("learn_home")), "Kinyarwanda 1")
        self.assertContains(self.client.get(reverse("course_detail", args=["k1"])), "Greetings")
        self.assertContains(self.client.get(self.url("lesson_detail")), "Mwaramutse")
        self.assertContains(self.client.get(self.url("lesson_flashcards")), "Murakoze")

    def test_a_recording_can_be_played_on_the_lesson_page(self):
        as_member(self.client)
        self.assertNotContains(self.client.get(self.url("lesson_detail")), "<audio")
        Phrase.objects.filter(kinyarwanda="Muraho").update(audio="phrases/muraho.mp3")
        response = self.client.get(self.url("lesson_detail"))
        self.assertContains(response, "/media/phrases/muraho.mp3")

    def test_dictionary_searches_both_languages(self):
        as_member(self.client)
        for term, found in (("thank", "Murakoze"), ("mwara", "Good morning")):
            response = self.client.get(reverse("dictionary"), {"q": term})
            self.assertContains(response, found)
            self.assertEqual(len(response.context["phrases"]), 1)

    def test_leaderboard_is_ordered_by_points(self):
        as_member(self.client)
        LearnerStats.objects.create(user=make_user("second"), points=5)
        LearnerStats.objects.create(user=make_user("first"), points=50)
        response = self.client.get(reverse("leaderboard"))
        self.assertEqual([s.user.username for s in response.context["learners"]], ["first", "second"])


class SeedTests(TestCase):
    def test_sample_content_loads_once_and_every_quiz_works(self):
        from culture.models import Country, Event, Proverb
        call_command("seed_content", verbosity=0)
        counts = [m.objects.count() for m in (Course, Lesson, Phrase, Question, Proverb, Country, Event)]
        call_command("seed_content", verbosity=0)
        again = [m.objects.count() for m in (Course, Lesson, Phrase, Question, Proverb, Country, Event)]
        self.assertEqual(counts, again)
        self.assertGreaterEqual(Lesson.objects.count(), 10)
        for lesson in Lesson.objects.all():
            questions = build_questions(lesson)
            self.assertGreaterEqual(len(questions), 3, lesson.title)


# The four pillars, chapters and the learner's own tools (from the project report)

class ChapterBase(TestCase):
    def setUp(self):
        self.pillar = Pillar.objects.create(title="History", slug="history", title_rw="Amateka")
        self.course = Course.objects.create(title="History 1", slug="h1", pillar=self.pillar)
        self.lesson = self.chapter("Kingdom", "kingdom")
        self.learner = make_user("learner")

    def chapter(self, title, slug, status="published", **extra):
        lesson = Lesson.objects.create(
            course=self.course, title=title, slug=slug, status=status,
            body=f"Text about {title}.", **extra)
        Question.objects.create(lesson=lesson, prompt=f"Question on {title}?",
                                correct_answer="Yes", wrong_answer_1="No")
        return lesson

    def pass_quiz(self, user, lesson):
        record_result(user, lesson, 1, 1)


class DraftTests(ChapterBase):
    def setUp(self):
        super().setUp()
        self.author = make_user("writer")
        self.draft = self.chapter("Secret draft", "secret", status="draft", author=self.author)
        Phrase.objects.create(lesson=self.draft, kinyarwanda="Ibanga", english="Secretword")

    def test_a_draft_cannot_be_opened(self):
        as_member(self.client)
        for name in ("lesson_detail", "lesson_quiz", "lesson_flashcards"):
            self.assertEqual(self.client.get(reverse(name, args=["h1", "secret"])).status_code, 404)

    def test_a_draft_does_not_leak_into_lists_or_search(self):
        as_member(self.client)
        for url in (reverse("course_detail", args=["h1"]), reverse("dictionary"),
                    reverse("search") + "?q=Secret", self.pillar.get_absolute_url(), "/"):
            response = self.client.get(url)
            self.assertNotContains(response, "Secret draft")
            self.assertNotContains(response, "Ibanga")

    def test_the_writer_can_preview_their_draft(self):
        self.client.force_login(self.author)
        self.assertContains(self.client.get(self.draft.get_absolute_url()), "Text about Secret draft")


class PillarTests(ChapterBase):
    def test_the_starter_content_fills_all_four_pillars(self):
        call_command("seed_content", verbosity=0)
        for slug in ("language", "history", "arts-and-music", "heritage-and-environment"):
            pillar = Pillar.objects.get(slug=slug)
            chapters = Lesson.objects.published().filter(course__pillar=pillar)
            self.assertGreaterEqual(chapters.count(), 1, slug)
            for chapter in chapters:
                self.assertTrue(build_questions(chapter), f"{slug}: {chapter.slug} has no quiz")

    def test_a_pillar_lists_its_chapters(self):
        as_member(self.client)
        self.assertContains(self.client.get(self.pillar.get_absolute_url()), "Kingdom")

    def test_a_chapter_can_be_read_in_kinyarwanda(self):
        as_member(self.client)
        self.lesson.title_rw, self.lesson.body_rw = "Ubwami", "Inyandiko mu Kinyarwanda."
        self.lesson.save()
        response = self.client.get(self.lesson.get_absolute_url() + "?lang=rw")
        self.assertContains(response, "Inyandiko mu Kinyarwanda.")
        self.assertNotContains(response, "Text about Kingdom.")

    def test_a_missing_translation_is_said_plainly(self):
        as_member(self.client)
        response = self.client.get(self.lesson.get_absolute_url() + "?lang=rw")
        self.assertContains(response, "not yet been translated")
        self.assertContains(response, "Text about Kingdom.")

    def test_book_audio_and_video_are_offered(self):
        as_member(self.client)
        Lesson.objects.filter(pk=self.lesson.pk).update(
            book="chapters/a.pdf", audio="chapters/b.mp3", video="chapters/c.mp4")
        response = self.client.get(self.lesson.get_absolute_url())
        self.assertContains(response, "/media/chapters/a.pdf")
        self.assertContains(response, "<audio")
        self.assertContains(response, "<video")


class NoteTests(ChapterBase):
    def save(self, text):
        return self.client.post(reverse("note_save", args=[self.lesson.pk]), {"body": text})

    def test_my_note_is_kept_and_shown_only_to_me(self):
        self.client.force_login(self.learner)
        self.save("Remember the drum Kalinga")
        self.assertContains(self.client.get(reverse("note_list")), "Kalinga")
        self.client.force_login(make_user("other"))
        self.assertNotContains(self.client.get(reverse("note_list")), "Kalinga")
        self.assertNotContains(self.client.get(self.lesson.get_absolute_url()), "Kalinga")

    def test_saving_an_empty_note_removes_it(self):
        self.client.force_login(self.learner)
        self.save("Something")
        self.save("   ")
        self.assertFalse(Note.objects.exists())

    def test_a_visitor_cannot_save_notes(self):
        response = self.save("text")
        self.assertIn(reverse("login"), response["Location"])


class DashboardAndCertificateTests(ChapterBase):
    def setUp(self):
        super().setUp()
        self.second = self.chapter("Independence", "independence")
        Membership.objects.get_or_create(user=self.learner)
        self.client.force_login(self.learner)

    def claim(self, name="Keza Uwase"):
        return self.client.post(reverse("certificate_claim", args=["history"]), {"name": name})

    def test_the_dashboard_counts_progress_by_pillar(self):
        self.pass_quiz(self.learner, self.lesson)
        response = self.client.get(reverse("dashboard"))
        row = next(r for r in response.context["pillars"] if r["pillar"] == self.pillar)
        self.assertEqual((row["done"], row["total"], row["eligible"]), (1, 2, False))

    def test_no_certificate_until_every_chapter_is_passed(self):
        self.pass_quiz(self.learner, self.lesson)
        self.claim()
        self.assertFalse(Certificate.objects.exists())

    def test_a_certificate_can_be_checked_by_anyone(self):
        self.pass_quiz(self.learner, self.lesson)
        self.pass_quiz(self.learner, self.second)
        self.claim()
        self.claim()
        certificate = Certificate.objects.get()
        self.client.logout()
        page = self.client.get(reverse("certificate_verify", args=[certificate.code]))
        self.assertContains(page, "Keza Uwase")
        self.assertContains(page, "This certificate is real")

    def test_a_wrong_or_cancelled_code_is_not_accepted(self):
        page = self.client.get(reverse("certificate_verify", args=["UB-0000-0000-0000-0000"]))
        self.assertContains(page, "No certificate has this number", status_code=404)
        self.pass_quiz(self.learner, self.lesson)
        self.pass_quiz(self.learner, self.second)
        self.claim()
        Certificate.objects.update(revoked=True)
        certificate = Certificate.objects.get()
        page = self.client.get(reverse("certificate_verify", args=[certificate.code]))
        self.assertContains(page, "cancelled")
        self.assertNotContains(page, "This certificate is real")


class LiveSessionTests(ChapterBase):
    def setUp(self):
        super().setUp()
        self.session = LiveSession.objects.create(
            title="Ask an elder", host=make_user("elder"),
            starts_at=timezone.now() + timedelta(days=3),
            join_url="https://meet.example.com/private-room")

    def test_the_joining_link_is_only_for_registered_members(self):
        as_member(self.client)
        url = reverse("live_session_detail", args=[self.session.pk])
        self.assertNotContains(self.client.get(url), "private-room")
        self.client.force_login(self.learner)
        self.assertNotContains(self.client.get(url), "private-room")
        self.client.post(reverse("live_session_register", args=[self.session.pk]))
        self.assertContains(self.client.get(url), "private-room")

    def test_only_secure_links_are_accepted(self):
        self.session.join_url = "http://meet.example.com/room"
        with self.assertRaises(ValidationError):
            self.session.full_clean()


class OfflineTests(ChapterBase):
    def test_the_saved_copy_of_a_chapter_holds_nothing_personal(self):
        self.client.force_login(self.learner)
        Note.objects.create(user=self.learner, lesson=self.lesson, body="my private note")
        response = self.client.get(reverse("offline_lesson", args=[self.lesson.pk]))
        self.assertContains(response, "Text about Kingdom.")
        for private in ("learner", "my private note", "csrfmiddlewaretoken", "Log out"):
            self.assertNotContains(response, private)

    def test_a_draft_has_no_saved_copy(self):
        as_member(self.client)
        draft = self.chapter("Draft", "draft", status="draft")
        self.assertEqual(self.client.get(reverse("offline_lesson", args=[draft.pk])).status_code, 404)

    def test_the_app_files_are_served(self):
        worker = self.client.get("/sw.js")
        self.assertEqual(worker["Content-Type"], "text/javascript; charset=utf-8")
        manifest = self.client.get("/manifest.webmanifest")
        self.assertEqual(manifest.json()["name"], "Ubumenyi Hub")
        self.assertEqual(self.client.get("/offline/").status_code, 200)

    def test_every_file_kept_for_offline_use_exists(self):
        # One missing file would stop the browser from installing offline support.
        from django.contrib.staticfiles import finders

        from .views import SHELL
        for path in SHELL:
            self.assertIsNotNone(finders.find(path), path)
        self.assertTrue(any(path.endswith(".woff2") for path in SHELL), "fonts missing")
