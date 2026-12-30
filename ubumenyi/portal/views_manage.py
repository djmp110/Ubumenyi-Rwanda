"""The admin portal. Each view says which role may open it, and every change is recorded."""
from django.contrib import messages
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Count, Max, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.core.exceptions import PermissionDenied

from community import moderation
from community.models import Report
from culture.models import Country, CulturalStory, Event, MediaItem, Proverb
from learn.models import Certificate, Lesson, LiveSession
from security import audit, mail
from security.roles import is_moderator
from security.models import AuditEvent, EmailVerification, TwoFactor
from security.views import password_ok

from . import numbers, tasks
from .access import role_of, staff_page
from .examples import EXAMPLES
from .models import Membership, Suggestion
from .roles import membership_of, role_key, set_role
from .forms import (
    ChapterForm, CountryForm, MediaForm, NewCountryForm, PhraseFormSet, ProverbForm,
    QuestionFormSet, SessionForm, StaffEventForm,
)


def _page(request, queryset, per_page=25):
    return Paginator(queryset, per_page).get_page(request.GET.get("page"))


# Each teacher works on their own things. Publishers work on everything.

def _chapters(user):
    everything = Lesson.objects.select_related("course__pillar", "author")
    return everything if user.has_perm("learn.publish_lesson") else everything.filter(author=user)


def _media(user):
    everything = MediaItem.objects.select_related("author", "country")
    if user.has_perm("culture.publish_mediaitem"):
        return everything
    return everything.filter(author=user)


def _sessions(user):
    everything = LiveSession.objects.select_related("host", "pillar")
    return everything if user.has_perm("learn.delete_livesession") else everything.filter(host=user)


def _events(user):
    everything = Event.objects.all()
    return everything if is_moderator(user) else everything.filter(created_by=user)


@staff_page()
def home(request):
    user = request.user
    context = {
        "role": role_of(user),
        "my_drafts": _chapters(user).filter(status="draft", author=user)[:8],
        "sessions": _sessions(user).filter(
            is_cancelled=False, starts_at__gte=timezone.now()).order_by("starts_at")[:5],
        "tiles": [("Your chapters", Lesson.objects.filter(author=user).count()),
                  ("Your library uploads", user.uploads.count())],
        "tasks": tasks.tasks_for(user),
        "task_intro": tasks.INTROS[tasks.role_of_page(user)],
    }
    if user.has_perm("learn.publish_lesson"):
        open_reports = Report.objects.filter(resolved=False).count()
        context.update({
            "waiting_chapters": Lesson.objects.filter(status="submitted")
            .select_related("course", "author"),
            "waiting_media": MediaItem.objects.filter(status="submitted").select_related("author"),
            "waiting_stories": CulturalStory.objects.filter(is_waiting=True).select_related("user"),
            "waiting_events": Event.objects.filter(is_waiting=True).select_related("created_by"),
            "open_reports": open_reports,
            "tiles": [
                ("Users", numbers.people().filter(is_staff=False).count()),
                ("Published chapters", Lesson.objects.published().count()),
                ("Library items", MediaItem.objects.published().count()),
                ("Open reports", open_reports),
            ],
        })
    if user.is_superuser:
        context["events"] = AuditEvent.objects.all()[:8]
        context["role_requests"] = tasks.role_requests().count()
    return render(request, "portal/manage/home.html", context)


# Chapters

@staff_page("learn.change_lesson")
def chapters(request):
    status = request.GET.get("status", "")
    queryset = _chapters(request.user).order_by("course__order", "order", "pk")
    if status in dict(Lesson.STATUSES):
        queryset = queryset.filter(status=status)
    return render(request, "portal/manage/chapters.html", {
        "page": _page(request, queryset), "status": status, "statuses": Lesson.STATUSES,
    })


@staff_page("learn.change_lesson")
def chapter_edit(request, pk=None):
    lesson = get_object_or_404(_chapters(request.user), pk=pk) if pk else Lesson()
    publisher = request.user.has_perm("learn.publish_lesson")
    if pk and lesson.status == "published" and not publisher:
        raise PermissionDenied  # a published chapter changes only through a publisher
    form = ChapterForm(request.POST or None, request.FILES or None, instance=lesson)
    questions = QuestionFormSet(request.POST or None, instance=lesson)
    words = PhraseFormSet(request.POST or None, request.FILES or None, instance=lesson)
    if (request.method == "POST" and form.is_valid() and questions.is_valid()
            and words.is_valid()):
        lesson = form.save(commit=False)
        if not pk:
            lesson.author, lesson.status = request.user, "draft"
        elif lesson.status == "submitted" and not publisher:
            lesson.status = "draft"  # changed after sending: it must be sent again
        lesson.save()
        questions.instance = words.instance = lesson
        questions.save()
        _save_words(lesson, words)
        audit.log(request, "chapter_saved", lesson.title)
        messages.success(request, "The chapter is saved.")
        return redirect("manage_chapter_edit", pk=lesson.pk)
    return render(request, "portal/manage/chapter_form.html", {
        "form": form, "questions": questions, "words": words,
        "lesson": lesson if pk else None,
    })


def _save_words(lesson, words):
    """New words go after the ones already in the chapter."""
    last = lesson.phrases.aggregate(last=Max("order"))["last"] or 0
    changed = words.save(commit=False)
    for gone in words.deleted_objects:
        gone.delete()
    for word in changed:
        if not word.pk:
            last += 1
            word.order = last
        word.save()


def _change_status(request, thing, action, publisher, kind):
    """Move a chapter or library item between draft, waiting and published."""
    if action == "submit" and thing.status == "draft":
        thing.status = "submitted"
    elif not publisher:
        raise PermissionDenied
    elif action == "publish" and thing.status != "published":
        thing.status, thing.reviewed_by = "published", request.user
        thing.published_at = timezone.now()
    elif action == "send_back" and thing.status == "submitted":
        thing.status = "draft"
    elif action == "unpublish" and thing.status == "published":
        thing.status = "draft"
    else:
        raise Http404
    thing.save(update_fields=["status", "reviewed_by", "published_at"])
    words = {"submit": "sent for review", "publish": "published",
             "send_back": "sent back", "unpublish": "taken off the site"}
    audit.log(request, f"{kind}_{words[action].split()[0]}", thing.title)
    messages.success(request, f"“{thing.title}” was {words[action]}.")


@require_POST
@staff_page("learn.change_lesson")
def chapter_action(request, pk, action):
    lesson = get_object_or_404(_chapters(request.user), pk=pk)
    _change_status(request, lesson, action,
                   request.user.has_perm("learn.publish_lesson"), "chapter")
    return redirect("manage_chapters")


# Library

@staff_page("culture.change_mediaitem")
def media_list(request):
    status = request.GET.get("status", "")
    queryset = _media(request.user)
    if status in dict(MediaItem.STATUSES):
        queryset = queryset.filter(status=status)
    return render(request, "portal/manage/media.html", {
        "page": _page(request, queryset), "status": status, "statuses": MediaItem.STATUSES,
    })


@staff_page("culture.change_mediaitem")
def media_edit(request, pk=None):
    item = get_object_or_404(_media(request.user), pk=pk) if pk else MediaItem()
    publisher = request.user.has_perm("culture.publish_mediaitem")
    if pk and item.status == "published" and not publisher:
        raise PermissionDenied
    form = MediaForm(request.POST or None, request.FILES or None, instance=item)
    if request.method == "POST" and form.is_valid():
        item = form.save(commit=False)
        if not pk:
            item.author, item.status = request.user, "draft"
        elif item.status == "submitted" and not publisher:
            item.status = "draft"
        item.save()
        audit.log(request, "library_saved", item.title)
        messages.success(request, "Saved in the library.")
        return redirect("manage_media")
    return render(request, "portal/manage/media_form.html", {
        "form": form, "item": item if pk else None,
    })


@require_POST
@staff_page("culture.change_mediaitem")
def media_action(request, pk, action):
    item = get_object_or_404(_media(request.user), pk=pk)
    _change_status(request, item, action,
                   request.user.has_perm("culture.publish_mediaitem"), "library")
    return redirect("manage_media")


# Live sessions

@staff_page("learn.change_livesession")
def sessions(request):
    return render(request, "portal/manage/sessions.html", {
        "page": _page(request, _sessions(request.user)
                      .annotate(people=Count("attendees")).order_by("-starts_at")),
    })


@staff_page("learn.change_livesession")
def session_edit(request, pk=None):
    session = get_object_or_404(_sessions(request.user), pk=pk) if pk else LiveSession()
    form = SessionForm(request.POST or None, instance=session)
    if request.method == "POST" and form.is_valid():
        session = form.save(commit=False)
        if not pk:
            session.host = request.user
        session.save()
        audit.log(request, "session_saved", session.title)
        messages.success(request, "The session is saved.")
        return redirect("manage_sessions")
    return render(request, "portal/manage/session_form.html", {
        "form": form, "session": session if pk else None,
        "people": session.attendees.order_by("username") if pk else [],
    })


@require_POST
@staff_page("learn.change_livesession")
def session_cancel(request, pk):
    session = get_object_or_404(_sessions(request.user), pk=pk)
    session.is_cancelled = not session.is_cancelled
    session.save(update_fields=["is_cancelled"])
    audit.log(request, "session_cancelled" if session.is_cancelled else "session_restored",
              session.title)
    return redirect("manage_sessions")


# Events

@staff_page("culture.change_event")
def events(request):
    return render(request, "portal/manage/events.html", {
        "page": _page(request, _events(request.user).annotate(people=Count("interested"))
                      .order_by("-starts_at")),
    })


@staff_page("culture.change_event")
def event_edit(request, pk=None):
    event = get_object_or_404(_events(request.user), pk=pk) if pk else Event()
    form = StaffEventForm(request.POST or None, request.FILES or None, instance=event)
    if request.method == "POST" and form.is_valid():
        event = form.save(commit=False)
        if not pk:
            event.created_by = request.user
        event.save()
        audit.log(request, "event_saved", event.title)
        messages.success(request, "The event is saved.")
        return redirect("manage_events")
    return render(request, "portal/manage/simple_form.html", {
        "form": form, "title": "Edit event" if pk else "New event", "back": "manage_events",
        "example": "" if pk else "event",
    })


@require_POST
@staff_page("culture.change_event")
def event_toggle(request, pk):
    event = get_object_or_404(_events(request.user), pk=pk)
    if event.is_waiting and not is_moderator(request.user):
        raise PermissionDenied
    event.is_hidden, event.is_waiting = not event.is_hidden, False
    event.save(update_fields=["is_hidden", "is_waiting"])
    audit.log(request, "event_hidden" if event.is_hidden else "event_shown", event.title)
    return redirect("manage_events")


# Countries

@staff_page("culture.change_country")
def countries(request):
    return render(request, "portal/manage/countries.html", {
        "countries": Country.objects.order_by("name"),
    })


@staff_page("culture.change_country")
def country_edit(request, pk=None):
    if not pk and not request.user.has_perm("culture.add_country"):
        raise PermissionDenied
    country = get_object_or_404(Country, pk=pk) if pk else Country()
    kind = CountryForm if pk else NewCountryForm
    form = kind(request.POST or None, request.FILES or None, instance=country)
    if request.method == "POST" and form.is_valid():
        form.save()
        audit.log(request, "country_saved", country.name)
        messages.success(request, "Saved.")
        return redirect("manage_countries")
    return render(request, "portal/manage/simple_form.html", {
        "form": form, "title": country.name if pk else "New country", "back": "manage_countries",
        "example": "" if pk else "country",
    })


# Proverbs

@staff_page("culture.change_proverb")
def proverbs(request):
    return render(request, "portal/manage/proverbs.html", {
        "page": _page(request, Proverb.objects.order_by("pk")),
    })


@staff_page("culture.change_proverb")
def proverb_edit(request, pk=None):
    proverb = get_object_or_404(Proverb, pk=pk) if pk else Proverb()
    form = ProverbForm(request.POST or None, instance=proverb)
    if request.method == "POST" and form.is_valid():
        form.save()
        audit.log(request, "proverb_saved", proverb.text)
        messages.success(request, "The proverb is saved.")
        return redirect("manage_proverbs")
    return render(request, "portal/manage/simple_form.html", {
        "form": form, "title": "Edit proverb" if pk else "New proverb",
        "back": "manage_proverbs", "example": "" if pk else "proverb",
    })


@staff_page()
def examples(request):
    return render(request, "portal/manage/examples.html", {
        "examples": [(item, not item["needs"] or request.user.has_perm(item["needs"]))
                     for item in EXAMPLES.values()],
    })


# What agents sent

def _review(request, thing, action, kind):
    if action not in ("approve", "refuse"):
        raise Http404
    thing.is_waiting = False
    thing.is_hidden = action == "refuse"
    thing.save(update_fields=["is_waiting", "is_hidden"])
    audit.log(request, f"{kind}_{action}d", thing.title)
    messages.success(request, f"\u201c{thing.title}\u201d was "
                     + ("approved." if action == "approve" else "not accepted."))
    return redirect("manage_home")


@require_POST
@staff_page("community.change_report")
def story_review(request, pk, action):
    story = get_object_or_404(CulturalStory, pk=pk, is_waiting=True)
    return _review(request, story, action, "story")


@require_POST
@staff_page("community.change_report")
def event_review(request, pk, action):
    event = get_object_or_404(Event, pk=pk, is_waiting=True)
    return _review(request, event, action, "event")


@staff_page("community.change_report")
def suggestions(request):
    return render(request, "portal/manage/suggestions.html", {
        "page": _page(request, Suggestion.objects.select_related("user")),
    })


# Moderation

@staff_page("community.change_report")
def reports(request):
    return render(request, "portal/manage/reports.html", {
        "page": _page(request, Report.objects.filter(resolved=False).select_related(
            "reporter", "story", "comment__user", "topic", "reply__author", "message__sender",
            "item_comment__user", "item_comment__media", "item_comment__lesson")
            .order_by("-created_at")),
    })


@require_POST
@staff_page("community.change_report")
def report_action(request, pk, action):
    report = get_object_or_404(Report, pk=pk, resolved=False)
    if action == "hide":
        moderation.hide(request, report)
        messages.success(request, "It is now hidden.")
    elif action == "dismiss":
        moderation.dismiss(report)
        audit.log(request, "report_dismissed", f"report {report.pk}")
        messages.info(request, "The report was closed.")
    else:
        raise Http404
    return redirect("manage_reports")


# Users and roles: the owner only

@staff_page(owner_only=True)
def users(request):
    query = request.GET.get("q", "").strip()
    asked = request.GET.get("asked") == "1"
    queryset = tasks.role_requests() if asked else User.objects.all()
    queryset = queryset.select_related("membership").prefetch_related("groups").order_by(
        "username")
    if query:
        queryset = queryset.filter(Q(username__icontains=query) | Q(email__icontains=query))
    return render(request, "portal/manage/users.html", {
        "page": _page(request, queryset), "query": query, "asked": asked,
    })


@staff_page(owner_only=True)
def user_detail(request, pk):
    person = get_object_or_404(User, pk=pk)
    if request.method == "POST":
        _change_user(request, person)
        return redirect("manage_user", pk=person.pk)
    return render(request, "portal/manage/user.html", {
        "person": person, "role": role_of(person), "roles": Membership.ROLES,
        "role_key": role_key(person), "wanted": getattr(membership_of(person), "wanted", ""),
        "membership": membership_of(person),
        "locked": person == request.user or person.is_superuser,
        "has_two_factor": TwoFactor.objects.filter(
            user=person, confirmed_at__isnull=False).exists(),
    })


def _change_user(request, person):
    if person == request.user or person.is_superuser:
        messages.error(request, "Owner accounts cannot be changed here.")
        return
    if not password_ok(request, request.POST.get("password", "")):
        return
    action = request.POST.get("do")
    wanted = getattr(membership_of(person), "wanted", "")
    if action == "approve" and wanted:
        action, role = "role", wanted
    else:
        role = request.POST.get("role")
    names = dict(Membership.ROLES)
    if action == "role" and role in names:
        set_role(person, role)
        audit.log(request, "role_changed", f"{person.username}: {names[role]}")
        mail.notify_account_change(person, f"your role was changed to {names[role]}")
    elif action == "refuse" and wanted:
        Membership.objects.filter(user=person).update(wanted="")
        audit.log(request, "role_refused", f"{person.username}: {names[wanted]}")
        mail.notify_account_change(person, f"your request to be {names[wanted]} was not accepted")
    elif action in ("block", "unblock"):
        person.is_active = action == "unblock"
        person.save(update_fields=["is_active"])
        if action == "block":  # an old confirmation link must not undo this
            EmailVerification.objects.filter(user=person).delete()
        audit.log(request, f"user_{action}ed", person.username)
    elif action == "reset":
        TwoFactor.objects.filter(user=person).delete()
        audit.log(request, "two_factor_reset", person.username)
        mail.notify_account_change(person, "two-step login was reset by an administrator")
    else:
        raise Http404
    messages.success(request, f"{person.username} was updated.")


# Certificates and the record of actions

@staff_page(owner_only=True)
def certificates(request):
    return render(request, "portal/manage/certificates.html", {
        "page": _page(request, Certificate.objects.select_related("user", "pillar")),
    })


@require_POST
@staff_page(owner_only=True)
def certificate_toggle(request, pk):
    certificate = get_object_or_404(Certificate, pk=pk)
    certificate.revoked = not certificate.revoked
    certificate.save(update_fields=["revoked"])
    audit.log(request, "certificate_cancelled" if certificate.revoked
              else "certificate_restored", certificate.code)
    return redirect("manage_certificates")


@staff_page("security.view_auditevent")
def activity(request):
    return render(request, "portal/manage/activity.html", {
        "page": _page(request, AuditEvent.objects.all(), 50),
    })
