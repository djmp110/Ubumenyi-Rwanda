from django.contrib import messages
from django.contrib.auth.decorators import login_not_required, login_required
from django.db.models import Count, Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.templatetags.static import static
from django.utils import timezone
from django.views.decorators.http import require_POST

from community.feedback import feedback
from security import audit

from .certificates import completed_ids, new_code, pillar_rows
from .models import (
    Certificate, Course, LearnerStats, Lesson, LessonProgress, LiveSession, Note, Phrase,
    Pillar,
)
from .quiz import PASS_PERCENT, build_questions, mark, percent_of, record_result


def _visible(request):
    return Lesson.objects.visible_to(request.user).select_related("course__pillar")


def _lesson(request, course_slug, lesson_slug):
    """A chapter this visitor may see, or "page not found"."""
    return get_object_or_404(_visible(request), course__slug=course_slug, slug=lesson_slug)


def _with_lesson_counts(courses, visible, done):
    by_course = {}
    for lesson in visible:
        by_course.setdefault(lesson.course_id, []).append(lesson)
    for course in courses:
        lessons = by_course.get(course.pk, [])
        course.lesson_total = len(lessons)
        course.lesson_done = sum(1 for lesson in lessons if lesson.pk in done)
    return courses


def learn_home(request):
    done = completed_ids(request.user)
    courses = _with_lesson_counts(
        list(Course.objects.all()), Lesson.objects.published(), done)
    stats = None
    if request.user.is_authenticated:
        stats = LearnerStats.objects.filter(user=request.user).first()
    # The special words have their own section, one card for each topic.
    topics = list(_visible(request).filter(course__subject="ikeshamvugo")
                  .annotate(word_total=Count("phrases")).order_by("course__order", "order", "pk"))
    for topic in topics:
        topic.is_done = topic.pk in done
    return render(request, "learn/learn_home.html", {
        "topics": topics,
        "pillars": Pillar.objects.all(),
        "languages": [c for c in courses if c.subject == "kinyarwanda"],
        "cultures": [c for c in courses if c.subject == "culture"],
        "stats": stats,
        "streak": stats.current_streak(timezone.localdate()) if stats else 0,
    })


def pillar_detail(request, slug):
    pillar = get_object_or_404(Pillar, slug=slug)
    done = completed_ids(request.user)
    lessons = list(_visible(request).filter(course__pillar=pillar)
                   .order_by("course__order", "order", "pk"))
    for lesson in lessons:
        lesson.is_done = lesson.pk in done
    special = [l for l in lessons if l.course.subject == "ikeshamvugo"]
    return render(request, "learn/pillar_detail.html", {
        "pillar": pillar,
        "lessons": [l for l in lessons if l not in special],
        "special": special,
    })


def course_detail(request, course_slug):
    course = get_object_or_404(Course, slug=course_slug)
    done = completed_ids(request.user)
    lessons = list(_visible(request).filter(course=course))
    for lesson in lessons:
        lesson.is_done = lesson.pk in done
    return render(request, "learn/course_detail.html", {
        "course": course,
        "lessons": lessons,
        "next_lesson": next((l for l in lessons if not l.is_done), None),
    })


def lesson_detail(request, course_slug, lesson_slug):
    lesson = _lesson(request, course_slug, lesson_slug)
    lessons = list(_visible(request).filter(course=lesson.course))
    position = [l.pk for l in lessons].index(lesson.pk)
    kinyarwanda = request.GET.get("lang") == "rw"
    translated = bool(lesson.body_rw)
    note = None
    if request.user.is_authenticated:
        note = Note.objects.filter(user=request.user, lesson=lesson).first()
    return render(request, "learn/lesson_detail.html", {
        "lesson": lesson,
        "kinyarwanda": kinyarwanda,
        "title": (kinyarwanda and lesson.title_rw) or lesson.title,
        "body": lesson.body_rw if kinyarwanda and translated else lesson.body,
        "missing_translation": kinyarwanda and not translated and bool(lesson.body),
        "note": note,
        "phrases": lesson.phrases.all(),
        # Saved together with the chapter, so the words can be heard without internet.
        "sounds": " ".join(dict.fromkeys(p.audio.url for p in lesson.phrases.all() if p.audio)),
        "previous": lessons[position - 1] if position else None,
        "following": lessons[position + 1] if position + 1 < len(lessons) else None,
        "has_quiz": bool(build_questions(lesson)),
        "feedback": feedback(request.user, "chapter", lesson),
    })


def lesson_flashcards(request, course_slug, lesson_slug):
    lesson = _lesson(request, course_slug, lesson_slug)
    return render(request, "learn/flashcards.html", {
        "lesson": lesson, "phrases": lesson.phrases.all(),
    })


def lesson_quiz(request, course_slug, lesson_slug):
    lesson = _lesson(request, course_slug, lesson_slug)
    questions = build_questions(lesson)
    context = {"lesson": lesson, "questions": questions, "pass_percent": PASS_PERCENT}

    if request.method == "POST":
        results = mark(questions, request.POST)
        correct = sum(r["is_right"] for r in results)
        context.update({
            "results": results,
            "correct": correct,
            "percent": percent_of(correct, len(results)),
            "earned": 0,
        })
        # A draft being previewed by its writer earns nothing.
        if request.user.is_authenticated and results and lesson.status == "published":
            context["earned"] = record_result(request.user, lesson, correct, len(results))
        context["passed"] = context["percent"] >= PASS_PERCENT

    return render(request, "learn/quiz.html", context)


def ikeshamvugo(request):
    """The special words, topic by topic: what not to say and what to say."""
    lessons = list(_visible(request).filter(course__subject="ikeshamvugo")
                   .prefetch_related("phrases").order_by("course__order", "order", "pk"))
    for lesson in lessons:
        lesson.words = list(lesson.phrases.all())
    return render(request, "learn/ikeshamvugo.html", {"lessons": lessons})


def dictionary(request):
    query = request.GET.get("q", "").strip()
    phrases = (Phrase.objects.filter(lesson__status="published")
               .select_related("lesson__course").order_by("kinyarwanda"))
    if query:
        phrases = phrases.filter(
            Q(kinyarwanda__icontains=query) | Q(english__icontains=query)
            | Q(instead_of__icontains=query)
        )
    return render(request, "learn/dictionary.html", {"phrases": list(phrases), "q": query})


def leaderboard(request):
    learners = (
        LearnerStats.objects.filter(points__gt=0, user__is_active=True)
        .select_related("user__cultural_profile")
        .order_by("-points", "user__username")[:20]
    )
    return render(request, "learn/leaderboard.html", {"learners": learners})


@login_required
def my_progress(request):
    stats, _ = LearnerStats.objects.get_or_create(user=request.user)
    progress = (
        LessonProgress.objects.filter(user=request.user, lesson__status="published")
        .select_related("lesson__course")
        .order_by("lesson__course__order", "lesson__order")
    )
    return render(request, "learn/my_progress.html", {
        "stats": stats,
        "streak": stats.current_streak(timezone.localdate()),
        "progress": progress,
        "completed": sum(1 for row in progress if row.completed_at),
        "total_lessons": Lesson.objects.published().count(),
    })


# The learner's own tools. Each view reads only the signed-in member's records.

@login_required
@require_POST
def note_save(request, pk):
    lesson = get_object_or_404(_visible(request), pk=pk)
    body = request.POST.get("body", "").strip()[:3000]
    if body:
        Note.objects.update_or_create(user=request.user, lesson=lesson, defaults={"body": body})
        messages.success(request, "Your note is saved.")
    else:
        Note.objects.filter(user=request.user, lesson=lesson).delete()
        messages.info(request, "Your note was removed.")
    return redirect(lesson.get_absolute_url() + "#my-note")


@login_required
def note_list(request):
    return render(request, "learn/note_list.html", {
        "notes": Note.objects.filter(user=request.user).select_related("lesson__course"),
    })


@login_required
@require_POST
def certificate_claim(request, slug):
    pillar = get_object_or_404(Pillar, slug=slug)
    row = next(r for r in pillar_rows(request.user) if r["pillar"] == pillar)
    name = " ".join(request.POST.get("name", "").split())[:100]
    if row["certificate"]:
        return redirect("certificate_verify", code=row["certificate"].code)
    if not row["eligible"]:
        messages.error(request, "Pass every chapter quiz of this pillar first.")
    elif len(name) < 2:
        messages.error(request, "Write the name to put on the certificate.")
    else:
        certificate, created = Certificate.objects.get_or_create(
            user=request.user, pillar=pillar, defaults={"name": name, "code": new_code()})
        if created:
            audit.log(request, "certificate_issued", certificate.code)
        return redirect("certificate_verify", code=certificate.code)
    return redirect("dashboard")


@login_not_required
def certificate_check(request):
    code = request.GET.get("code", "").strip().upper()
    if code and code.replace("-", "").isalnum() and code.isascii():
        return redirect("certificate_verify", code=code)
    return render(request, "learn/certificate_check.html")


@login_not_required
def certificate_verify(request, code):
    certificate = (Certificate.objects.filter(code=code.upper())
                   .select_related("pillar", "user").first())
    return render(request, "learn/certificate.html",
                  {"certificate": certificate, "code": code},
                  status=200 if certificate else 404)


# Live sessions

def live_session_list(request):
    return render(request, "learn/live_session_list.html", {
        "sessions": [s for s in LiveSession.objects.filter(
            is_cancelled=False,
            starts_at__gte=timezone.now() - timezone.timedelta(hours=12),
        ).select_related("host", "pillar") if not s.has_ended()],
    })


def live_session_detail(request, pk):
    session = get_object_or_404(LiveSession.objects.select_related("host", "pillar"), pk=pk)
    registered = (request.user.is_authenticated
                  and session.attendees.filter(pk=request.user.pk).exists())
    return render(request, "learn/live_session_detail.html", {
        "session": session,
        "registered": registered,
        "may_see_link": registered or request.user == session.host
        or request.user.has_perm("learn.change_livesession"),
    })


@login_required
@require_POST
def live_session_register(request, pk):
    session = get_object_or_404(LiveSession, pk=pk, is_cancelled=False)
    if session.attendees.filter(pk=request.user.pk).exists():
        session.attendees.remove(request.user)
    elif not session.has_ended():
        session.attendees.add(request.user)
    return redirect(session)


# Offline use. Only public, published content is ever offered for saving.

SHELL = ["css/fonts.css", "css/site.css", "js/early.js", "js/site.js", "js/offline.js",
         "img/favicon.svg", "img/diamonds.svg", "img/icons.svg",
         "img/imigongo.svg", "img/lattice.svg", "img/lattice-gold.svg"] + [
    f"fonts/{name}-normal.woff2" for name in (
        "inter-latin-400", "inter-latin-500", "inter-latin-600", "inter-latin-700",
        "inter-latin-800", "noto-serif-latin-600", "noto-serif-latin-700")]


def offline_lesson(request, pk):
    """A copy of a chapter with nothing about the person who saved it."""
    lesson = get_object_or_404(Lesson.objects.published().select_related("course"), pk=pk)
    html = render_to_string("learn/offline_lesson.html", {
        "lesson": lesson, "phrases": lesson.phrases.all(),
    })
    response = HttpResponse(html)
    response["Cache-Control"] = "no-cache"
    return response


@login_not_required
def offline_page(request):
    response = HttpResponse(render_to_string("learn/offline.html"))
    response["Cache-Control"] = "public, max-age=3600"
    return response


@login_not_required
def service_worker(request):
    script = render_to_string("learn/sw.js", {"shell": [static(path) for path in SHELL]})
    response = HttpResponse(script, content_type="text/javascript; charset=utf-8")
    response["Cache-Control"] = "no-cache"
    return response


@login_not_required
def manifest(request):
    return JsonResponse({
        "name": "Ubumenyi Hub",
        "short_name": "Ubumenyi",
        "description": "The culture of Rwanda and its neighbours, and the Kinyarwanda language.",
        "start_url": "/",
        "scope": "/",
        "display": "standalone",
        "background_color": "#fafcfb",
        "theme_color": "#0b2b26",
        "icons": [
            {"src": static("img/icon-192.png"), "sizes": "192x192", "type": "image/png"},
            {"src": static("img/icon-512.png"), "sizes": "512x512", "type": "image/png"},
        ],
    }, content_type="application/manifest+json")
