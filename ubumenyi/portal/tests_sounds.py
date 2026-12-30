"""A Kinyarwanda speaker records each word; learners hear it wherever the word appears."""
from django.contrib.auth.models import Group, User
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from learn.models import Course, Lesson, Phrase
from security.models import AuditEvent
from security.testing import as_member, login_verified

WAV = b"RIFF\x24\x00\x00\x00WAVEfmt " + b"\x00" * 32


def wav(name="word.wav", data=WAV):
    return SimpleUploadedFile(name, data, "audio/wav")


def staff(name, role):
    user = User.objects.create_user(name, is_staff=True)
    user.groups.add(Group.objects.get(name=role))
    return user


class Base(TestCase):
    def setUp(self):
        call_command("setup_roles", verbosity=0)
        self.course = Course.objects.create(title="Words", slug="words")
        self.lesson = Lesson.objects.create(
            course=self.course, title="First", slug="first", status="published", order=1)
        self.one = self.word("muraho", "hello", 1)
        self.two = self.word("yego", "yes", 2)

    def word(self, kinyarwanda, english, order, lesson=None, **extra):
        return Phrase.objects.create(
            lesson=lesson or self.lesson, kinyarwanda=kinyarwanda, english=english,
            order=order, **extra)

    def give_sound(self, word):
        word.audio.save("x.wav", ContentFile(WAV))
        return word.audio.url

    def publisher(self):
        login_verified(self.client, staff("mutesi", "Content admin"))

    def record(self, word, file=None, **data):
        data["audio"] = file or wav()
        return self.client.post(reverse("manage_sound_record", args=[word.pk]), data)


class RecordingPageTests(Base):
    def test_the_list_counts_the_words_that_have_a_sound(self):
        self.give_sound(self.one)
        self.publisher()
        response = self.client.get(reverse("manage_sounds"))
        self.assertContains(response, "1 of 2 words have a sound")
        self.assertContains(response, reverse("manage_sound_record", args=[self.two.pk]))
        self.assertNotContains(response, reverse("manage_sound_record", args=[self.one.pk]))
        response = self.client.get(reverse("manage_sounds"), {"show": "all"})
        self.assertContains(response, reverse("manage_sound_record", args=[self.one.pk]))

    def test_the_record_page_shows_the_word_and_its_meaning(self):
        self.publisher()
        response = self.client.get(reverse("manage_sound_record", args=[self.one.pk]))
        self.assertContains(response, "muraho")
        self.assertContains(response, "hello")
        self.assertContains(response, 'type="file"')
        self.assertContains(response, "js/record.js")

    def test_only_the_record_page_may_use_the_microphone(self):
        self.publisher()
        page = self.client.get(reverse("manage_sound_record", args=[self.one.pk]))
        self.assertIn("microphone=(self)", page["Permissions-Policy"])
        self.assertIn("media-src 'self' blob:", page["Content-Security-Policy"])
        self.assertIn("script-src 'self'", page["Content-Security-Policy"])
        other = self.client.get(reverse("manage_sounds"))
        self.assertIn("microphone=()", other["Permissions-Policy"])
        self.assertNotIn("blob:", other["Content-Security-Policy"])

    def test_saving_a_recording_goes_on_to_the_next_word(self):
        self.publisher()
        response = self.record(self.one)
        self.assertRedirects(response, reverse("manage_sound_record", args=[self.two.pk]))
        self.one.refresh_from_db()
        self.assertTrue(self.one.audio.name.endswith(".wav"))
        self.assertTrue(AuditEvent.objects.filter(action="word_recorded").exists())

    def test_after_the_last_word_you_return_to_the_list(self):
        self.give_sound(self.one)
        self.publisher()
        self.assertRedirects(self.record(self.two), reverse("manage_sounds"))

    def test_a_file_that_is_not_sound_is_refused(self):
        self.publisher()
        response = self.record(self.one, wav(data=b"just some text"))
        self.assertEqual(response.status_code, 200)
        self.one.refresh_from_db()
        self.assertFalse(self.one.audio)

    def test_saving_without_a_recording_says_what_to_do(self):
        self.publisher()
        response = self.client.post(reverse("manage_sound_record", args=[self.one.pk]), {})
        self.assertContains(response, "Record the word or choose a file first")

    def test_the_same_word_with_the_same_meaning_shares_the_sound(self):
        twin = self.word("Muraho", "Hello", 3)
        self.publisher()
        self.record(self.one)
        twin.refresh_from_db()
        self.one.refresh_from_db()
        self.assertEqual(twin.audio.name, self.one.audio.name)

    def test_recording_again_or_removing_also_changes_the_shared_copy_only(self):
        twin = self.word("muraho", "hello", 3)
        own = self.word("muraho", "hello", 4)
        kept = self.give_sound(own)  # this copy has its own recording
        self.publisher()
        self.record(self.one)
        self.record(self.one, wav("better.wav"))
        for word in (self.one, twin, own):
            word.refresh_from_db()
        self.assertEqual(twin.audio.name, self.one.audio.name)
        self.assertEqual(own.audio.url, kept)
        self.client.post(reverse("manage_sound_record", args=[self.one.pk]), {"remove": "1"})
        twin.refresh_from_db()
        own.refresh_from_db()
        self.assertFalse(twin.audio)
        self.assertEqual(own.audio.url, kept)

    def test_the_same_spelling_with_another_meaning_needs_its_own_sound(self):
        other = self.word("yego", "a different meaning", 3)
        self.publisher()
        response = self.client.get(reverse("manage_sound_record", args=[self.two.pk]))
        self.assertContains(response, "also means")
        self.assertContains(response, "a different meaning")
        self.record(self.two)
        other.refresh_from_db()
        self.assertFalse(other.audio)

    def test_a_recording_can_be_removed(self):
        self.give_sound(self.one)
        self.publisher()
        self.client.post(reverse("manage_sound_record", args=[self.one.pk]), {"remove": "1"})
        self.one.refresh_from_db()
        self.assertFalse(self.one.audio)

    def test_the_admin_portal_links_to_the_sounds(self):
        self.publisher()
        self.assertContains(self.client.get(reverse("manage_home")),
                            f'href="{reverse("manage_sounds")}"')


class WhoMayRecordTests(Base):
    def test_a_learner_may_not(self):
        as_member(self.client)
        self.assertEqual(self.client.get(reverse("manage_sounds")).status_code, 403)
        self.assertEqual(self.record(self.one).status_code, 403)

    def test_a_visitor_is_sent_to_the_staff_login(self):
        response = self.client.get(reverse("manage_sounds"))
        self.assertTrue(response.url.startswith("/manage/login/"))

    def test_a_teacher_records_only_words_of_their_own_unpublished_chapters(self):
        teacher = staff("kalisa", "Teacher")
        draft = Lesson.objects.create(
            course=self.course, title="Mine", slug="mine", author=teacher)
        mine = self.word("oya", "no", 1, lesson=draft)
        login_verified(self.client, teacher)
        self.assertEqual(self.record(self.one).status_code, 404)
        self.assertEqual(self.record(mine).status_code, 302)
        response = self.client.get(reverse("manage_sounds"), {"show": "all"})
        self.assertContains(response, "oya")
        self.assertNotContains(response, "muraho")


class HearingTests(Base):
    def setUp(self):
        super().setUp()
        self.url = self.give_sound(self.one)
        self.member = as_member(self.client)

    def page(self, name, *args, **data):
        return self.client.get(reverse(name, args=args), data)

    def test_the_sound_is_wherever_the_word_is(self):
        for response in [
            self.page("lesson_detail", "words", "first"),
            self.page("dictionary"),
            self.page("lesson_flashcards", "words", "first"),
            self.page("offline_lesson", self.lesson.pk),
        ]:
            with self.subTest(page=response.request["PATH_INFO"]):
                self.assertContains(response, self.url)

    def test_it_is_in_the_ikeshamvugo_section(self):
        course = Course.objects.create(title="I", slug="ikeshamvugo", subject="ikeshamvugo")
        lesson = Lesson.objects.create(course=course, title="King", slug="k", status="published")
        url = self.give_sound(self.word("gutanga", "to die", 1, lesson, instead_of="gupfa"))
        self.assertContains(self.page("ikeshamvugo"), url)

    def test_a_word_without_a_recording_has_no_player(self):
        Phrase.objects.filter(pk=self.one.pk).update(audio="")
        self.assertNotContains(self.page("lesson_detail", "words", "first"), "<audio")

    def test_the_quiz_plays_the_word_it_asks_about_and_the_right_answer(self):
        address = reverse("lesson_quiz", args=["words", "first"])
        self.assertContains(self.client.get(address), self.url)
        self.assertContains(self.client.post(address, {}), self.url)

    def test_the_quiz_never_plays_the_answer_before_you_choose(self):
        Phrase.objects.filter(pk=self.one.pk).update(audio="")
        url = self.give_sound(self.two)  # the second question asks for the Kinyarwanda
        self.assertNotContains(self.page("lesson_quiz", "words", "first"), url)

    def test_the_home_page_word_card_and_greeting_have_sound(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, self.url)
        self.assertContains(response, "data-card-sound")

    def test_saving_a_chapter_for_offline_saves_its_word_sounds(self):
        response = self.page("lesson_detail", "words", "first")
        self.assertContains(response, f'data-sounds="{self.url}"')
