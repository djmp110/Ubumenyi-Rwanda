"""The user portal. Every view reads only the signed-in member's own records."""
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils import timezone

from culture.models import MediaItem
from learn.certificates import pillar_rows
from learn.models import LearnerStats, Lesson, LessonProgress, Note


@login_required
def home(request):
    if request.user.is_staff:  # teachers and administrators have their own portal
        return redirect("manage_home")
    stats = LearnerStats.objects.filter(user=request.user).first()
    done = LessonProgress.objects.filter(user=request.user, completed_at__isnull=False)
    next_chapter = (Lesson.objects.published().select_related("course")
                    .exclude(pk__in=done.values("lesson_id"))
                    .order_by("course__order", "order", "pk").first())
    return render(request, "portal/home.html", {
        "pillars": pillar_rows(request.user),
        "stats": stats,
        "streak": stats.current_streak(timezone.localdate()) if stats else 0,
        "next_chapter": next_chapter,
        "notes": Note.objects.filter(user=request.user).select_related("lesson__course")[:3],
        "sessions": request.user.live_sessions.filter(
            is_cancelled=False, starts_at__gte=timezone.now())[:3],
        "favourites": MediaItem.objects.published()
        .filter(saves__user=request.user).order_by("-saves__created_at")[:3],
    })


@login_required
def my_library(request):
    return render(request, "portal/my_library.html", {
        "items": MediaItem.objects.published()
        .filter(saves__user=request.user).order_by("-saves__created_at"),
    })


@login_required
def my_stories(request):
    return render(request, "portal/my_stories.html", {
        "stories": request.user.cultural_stories.for_cards(),
    })
