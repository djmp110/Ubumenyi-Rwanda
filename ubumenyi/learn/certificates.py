"""Progress by pillar, and who has earned a certificate."""
import secrets

from .models import Certificate, Lesson, LessonProgress, Pillar
from .quiz import build_questions


def new_code():
    text = secrets.token_hex(8).upper()
    return "UB-" + "-".join(text[i:i + 4] for i in range(0, 16, 4))


def completed_ids(user):
    if not user.is_authenticated:
        return set()
    return set(
        LessonProgress.objects.filter(user=user, completed_at__isnull=False)
        .values_list("lesson_id", flat=True)
    )


def pillar_rows(user):
    """For each pillar: how many of its chapters with a quiz the learner passed."""
    done = completed_ids(user)
    mine = {c.pillar_id: c for c in Certificate.objects.filter(user=user)}
    rows = []
    for pillar in Pillar.objects.all():
        chapters = [
            lesson for lesson in Lesson.objects.published().filter(course__pillar=pillar)
            if build_questions(lesson)
        ]
        passed = sum(1 for lesson in chapters if lesson.pk in done)
        certificate = mine.get(pillar.pk)
        rows.append({
            "pillar": pillar, "done": passed, "total": len(chapters),
            "certificate": certificate,
            "eligible": bool(chapters) and passed == len(chapters) and certificate is None,
        })
    return rows
