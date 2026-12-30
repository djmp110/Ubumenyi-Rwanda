"""Building quizzes, marking them, and keeping score."""
import random
from datetime import timedelta

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .models import LearnerStats, LessonProgress, Phrase

PASS_PERCENT = 70
POINTS_PER_ANSWER = 2
FINISH_BONUS = 10


def build_questions(lesson, rng=None):
    """Return the lesson's questions.

    The questions and their order never change between calls, only the order
    of the choices does. That lets the server mark an answer sheet without
    putting the right answers in the page.
    """
    rng = rng or random.Random()
    # Words of unpublished chapters must not appear among the choices.
    course_phrases = list(Phrase.objects.filter(lesson__course_id=lesson.course_id).filter(
        Q(lesson__status="published") | Q(lesson_id=lesson.pk)))
    lesson_phrases = [p for p in course_phrases if p.lesson_id == lesson.pk]
    questions = []

    for number, phrase in enumerate(lesson_phrases):
        # Ikeshamvugo is always asked the Rwandan way: what do you say instead?
        to_english = number % 2 == 0 and not phrase.instead_of
        field = "english" if to_english else "kinyarwanda"
        correct = getattr(phrase, field)
        # A phrase that shares a word or a meaning would also be a right answer.
        others = sorted({
            getattr(other, field) for other in course_phrases
            if other.english.casefold() != phrase.english.casefold()
            and other.kinyarwanda.casefold() != phrase.kinyarwanda.casefold()
        } - {correct})
        if not others:
            continue
        choices = rng.sample(others, min(3, len(others))) + [correct]
        rng.shuffle(choices)
        if phrase.instead_of:
            prompt = (f"What do you say instead of \u201c{phrase.instead_of}\u201d, "
                      f"meaning \u201c{phrase.english}\u201d?")
        elif to_english:
            prompt = f"What does \u201c{phrase.kinyarwanda}\u201d mean?"
        else:
            prompt = f"How do you say \u201c{phrase.english}\u201d in Kinyarwanda?"
        sound = phrase.audio.url if phrase.audio else ""
        questions.append({
            "key": f"p{phrase.pk}", "prompt": prompt, "choices": choices,
            "correct": correct, "explanation": phrase.note,
            "word": phrase.kinyarwanda,
            # Before answering, only when the question itself shows the Kinyarwanda word:
            # otherwise the sound would give the answer away.
            "prompt_sound": sound if to_english else "",
            "answer_sound": sound,
        })

    for written in lesson.questions.all():
        choices = [written.correct_answer] + [
            answer for answer in (
                written.wrong_answer_1, written.wrong_answer_2, written.wrong_answer_3,
            ) if answer and answer != written.correct_answer
        ]
        choices = list(dict.fromkeys(choices))
        rng.shuffle(choices)
        questions.append({
            "key": f"q{written.pk}", "prompt": written.prompt, "choices": choices,
            "correct": written.correct_answer, "explanation": written.explanation,
        })

    return questions


def mark(questions, answers):
    """Compare submitted answers with the right ones. Missing means wrong."""
    results = []
    for question in questions:
        given = answers.get(question["key"], "")
        results.append({**question, "given": given, "is_right": given == question["correct"]})
    return results


def percent_of(correct, total):
    return round(100 * correct / total) if total else 0


@transaction.atomic
def record_result(user, lesson, correct, total, today=None):
    """Save a quiz result and return the number of points it earned."""
    today = today or timezone.localdate()
    progress, _ = LessonProgress.objects.select_for_update().get_or_create(user=user, lesson=lesson)
    stats, _ = LearnerStats.objects.select_for_update().get_or_create(user=user)

    earned = max(0, correct - progress.best_correct) * POINTS_PER_ANSWER
    progress.best_correct = max(progress.best_correct, correct)
    progress.total = total
    if progress.completed_at is None and percent_of(correct, total) >= PASS_PERCENT:
        progress.completed_at = timezone.now()
        earned += FINISH_BONUS
    progress.save()

    if stats.last_active != today:
        followed_on = stats.last_active == today - timedelta(days=1)
        stats.streak = stats.streak + 1 if followed_on else 1
        stats.last_active = today
    stats.points += earned
    stats.save()
    return earned
