"""The user portal. Every view reads only the signed-in member's own records."""
import csv

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone

from culture.models import MediaItem
from learn.certificates import pillar_rows
from learn.models import LearnerStats, Lesson, LessonProgress, Note
from security import admin_code, audit
from security.ratelimit import limit
from security.roles import is_moderator

from . import numbers, tasks
from .forms import AgentPictureForm, SuggestionForm
from .models import Membership
from .roles import is_agent, is_shareholder, membership_of, set_role


@login_required
def home(request):
    if request.user.is_staff:  # teachers and administrators have their own portal
        return redirect("manage_home")
    if not membership_of(request.user):
        return redirect("choose_role")
    stats = LearnerStats.objects.filter(user=request.user).first()
    done = LessonProgress.objects.filter(user=request.user, completed_at__isnull=False)
    next_chapter = (Lesson.objects.published().select_related("course")
                    .exclude(pk__in=done.values("lesson_id"))
                    .order_by("course__order", "order", "pk").first())
    return render(request, "portal/home.html", {
        "tasks": tasks.tasks_for(request.user, next_chapter),
        "task_intro": tasks.INTROS[tasks.role_of_page(request.user)],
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
def choose_role(request):
    """Say who you are. Anything more than a student waits for the owner."""
    if request.user.is_staff:  # their role is the owner's to change
        return redirect("manage_home")
    code_problem = None
    if request.method == "POST":
        role = request.POST.get("role")
        if role == "admin":  # the code decides, not a request to the owner
            code_problem = admin_code.refusal(request, request.POST.get("admin_code", ""))
            if not code_problem:
                set_role(request.user, "admin")
                audit.log(request, "admin_made_with_code", request.user.username)
                messages.success(request, "You are an admin now.")
                return redirect("manage_home")
        elif role in dict(Membership.ROLES):
            membership, _ = Membership.objects.get_or_create(user=request.user)
            if role == "student":
                membership.role, membership.wanted = "student", ""
                messages.success(request, "You are a student now.")
            elif role == membership.role:
                membership.wanted = ""
            else:
                membership.wanted = role
                audit.log(request, "role_asked", f"{request.user.username}: {role}")
                messages.success(request, "Your request was sent to the site owner.")
            membership.save(update_fields=["role", "wanted"])
            return redirect("dashboard" if role == "student" else "choose_role")
        else:
            messages.error(request, "Choose one of the roles.")
    return render(request, "portal/choose_role.html", {
        "membership": membership_of(request.user), "roles": Membership.ROLES,
        "code_problem": code_problem,
    })


@login_required
@limit("upload", 10, 3600)
def agent_picture(request):
    """An agent sends a picture. It joins the admins' review list."""
    if not is_agent(request.user):
        raise PermissionDenied
    form = AgentPictureForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        item = form.save(commit=False)
        item.author, item.status = request.user, "submitted"
        item.save()
        audit.log(request, "library_submitted", item.title)
        messages.success(request, "Your picture was sent. An admin will check it.")
        return redirect("agent_picture")
    return render(request, "portal/agent_picture.html", {
        "form": form, "mine": request.user.uploads.all()[:20],
    })


@login_required
def agent_invite(request):
    """An agent's own link for bringing people in."""
    if not is_agent(request.user):
        raise PermissionDenied
    code = request.user.membership.invite()
    return render(request, "portal/agent_invite.html", {
        "link": request.build_absolute_uri(f"{reverse('signup')}?agent={code}"),
        # A count only: the list of members is for admins.
        "joined": Membership.objects.filter(
            invited_by=request.user, user__is_active=True).count(),
    })


def _may_see_numbers(user):
    if not (is_shareholder(user) or is_moderator(user)):
        raise PermissionDenied


@login_required
def site_numbers(request):
    _may_see_numbers(request.user)
    return render(request, "portal/numbers.html", {
        "numbers": numbers.site_numbers(),
        "base": "portal/base_manage.html" if request.user.is_staff else "portal/base_user.html",
    })


@login_required
def site_report(request):
    _may_see_numbers(request.user)
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = (
        f'attachment; filename="ubumenyi-report-{timezone.localdate()}.csv"')
    writer = csv.writer(response)
    writer.writerow(["What", "Number"])
    writer.writerows(numbers.site_numbers())
    audit.log(request, "report_downloaded")
    return response


@login_required
@limit("suggestion", 5, 3600)
def suggestions(request):
    if not is_shareholder(request.user):
        raise PermissionDenied
    form = SuggestionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        suggestion = form.save(commit=False)
        suggestion.user = request.user
        suggestion.save()
        messages.success(request, "Thank you. The admins can read it now.")
        return redirect("suggestions")
    return render(request, "portal/suggestions.html", {
        "form": form, "mine": request.user.suggestions.all()[:20],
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
