from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_not_required, login_required
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, F, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from community.feedback import feedback
from community.models import Block, Bookmark, Comment, Follow, Like, Report
from community.utils import safe_next
from learn.models import Course, LearnerStats, Lesson, LiveSession, Phrase, Pillar
from portal.roles import is_agent, may_contribute
from security.ratelimit import limit
from security.roles import is_moderator

from .forms import CulturalProfileForm, CulturalStoryForm, EventForm
from .models import (
    REGION, Country, CulturalProfile, CulturalStory, Event, MediaItem, Proverb, SavedItem, Tag,
)
from .services import greeting_for, proverb_of_the_day


# Helpers

def is_owner_or_moderator(user, obj):
    """True if the user owns obj or is staff/superuser."""
    owner = getattr(obj, "user", None) or getattr(obj, "created_by", None)
    return user.is_authenticated and (owner == user or is_moderator(user))


def require_contributor(user):
    if not may_contribute(user):
        raise PermissionDenied


def check_first(user, thing):
    """What an agent sends is shown only after an admin has looked at it."""
    if is_agent(user):
        thing.is_hidden = thing.is_waiting = True


def visible_stories(user):
    return CulturalStory.objects.visible_to(user).for_cards()


def upcoming_events():
    return (
        Event.objects.filter(is_hidden=False, starts_at__gte=timezone.now())
        .select_related("country")
        .order_by("starts_at")
    )


def page_of(request, queryset, per_page):
    return Paginator(queryset, per_page).get_page(request.GET.get("page"))


# Home

@login_not_required
def about(request):
    """What the platform is, for people deciding whether to join."""
    return render(request, "culture/about.html")


def featured_lessons():
    """One published chapter for each path, one with a video when there is one."""
    chosen = []
    for pillar in Pillar.objects.all():
        chapters = (Lesson.objects.published().filter(course__pillar=pillar)
                    .select_related("course__pillar").order_by("course__order", "order", "pk"))
        chapter = chapters.exclude(video="").first() or chapters.first()
        if chapter:
            chosen.append(chapter)
    return chosen


@login_not_required
def home(request):
    if not request.user.is_authenticated:
        return render(request, "culture/welcome.html")
    stories = visible_stories(request.user).filter(is_hidden=False)
    following_stories = list(stories.filter(user__follower_set__follower=request.user)[:3])
    card_phrases = [
        {"kinyarwanda": p.kinyarwanda, "english": p.english,
         "sound": p.audio.url if p.audio else ""}
        for p in Phrase.objects.filter(
            lesson__course__subject="kinyarwanda", lesson__status="published")
        .order_by("lesson__course__order", "lesson__order", "order")[:24]
    ]
    greeting = greeting_for(timezone.localtime().hour)
    library = MediaItem.objects.published().select_related("country")
    featured = library.filter(kind="video", country__slug="rwanda").order_by("pk").first()
    examples = [item for kind, number in (("video", 2), ("picture", 4), ("book", 2))
                for item in library.filter(kind=kind).exclude(
                    pk=featured.pk if featured else None).order_by("-published_at", "-pk")[:number]]
    countries = list(Country.objects.all())
    region = sorted((c for c in countries if c.slug in REGION), key=lambda c: REGION.index(c.slug))
    return render(request, "culture/home.html", {
        "featured": featured,
        "examples": examples,
        "region": region,
        "greeting": greeting,
        "greeting_word": Phrase.objects.filter(
            kinyarwanda__iexact=greeting["word"], lesson__status="published",
        ).exclude(audio="").first(),
        "proverb": proverb_of_the_day(timezone.localdate()),
        "card_phrases": card_phrases,
        "featured_lessons": featured_lessons(),
        "sessions": LiveSession.objects.filter(
            is_cancelled=False, starts_at__gte=timezone.now()).order_by("starts_at")[:3],
        "courses": Course.objects.annotate(
            lesson_count=Count("lessons", filter=Q(lessons__status="published")),
        ).filter(subject="kinyarwanda").order_by("order", "pk")[:4],
        "latest_stories": stories[:3],
        "popular_stories": stories.filter(like_count__gt=0).order_by("-like_count", "-views")[:3],
        "following_stories": following_stories,
        "events": upcoming_events()[:3],
        "countries": [c for c in countries if c.slug not in REGION],
    })


# Auth

@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("home")


# Members

def member_list(request):
    """The list of everyone. Only an admin may look through it."""
    if not is_moderator(request.user):
        raise PermissionDenied
    query = request.GET.get("q", "").strip()
    role = request.GET.get("role", "")
    members = (
        User.objects.filter(is_active=True)
        .select_related("cultural_profile__country")
        .annotate(
            story_count=Count(
                "cultural_stories",
                filter=Q(cultural_stories__is_hidden=False),
                distinct=True,
            ),
            follower_count=Count("follower_set", distinct=True),
        )
        .order_by("username")
    )
    if query:
        members = members.filter(
            Q(username__icontains=query) | Q(cultural_profile__region__icontains=query)
        )
    if role:
        members = members.filter(cultural_profile__cultural_role=role)
    return render(request, "culture/member_list.html", {
        "page": page_of(request, members, 12),
        "q": query,
        "role": role,
        "roles": CulturalProfile.ROLE_CHOICES,
    })


# Cultural profile (one per user)

@login_required
def profile_create(request, user_id):
    user_obj = get_object_or_404(User, pk=user_id)

    if not (request.user == user_obj or is_moderator(request.user)):
        messages.error(request, "You can only create your own profile.")
        return redirect("home")

    if getattr(user_obj, "cultural_profile", None):
        return redirect("profile_detail", pk=user_obj.cultural_profile.pk)

    if request.method == "POST":
        form = CulturalProfileForm(request.POST, request.FILES)
        form.instance.user = user_obj
        if form.is_valid():
            profile = form.save()
            messages.success(request, "Cultural profile created.")
            return redirect("profile_detail", pk=profile.pk)
        messages.error(request, "Please fix the errors below.")
    else:
        form = CulturalProfileForm()

    return render(request, "culture/profile_form.html", {
        "form": form, "action": "Create", "owner": user_obj,
    })


def profile_detail(request, pk):
    profile = get_object_or_404(
        CulturalProfile.objects.select_related("user", "country"), pk=pk, user__is_active=True,
    )
    member = profile.user
    return render(request, "culture/profile_detail.html", {
        "profile": profile,
        "member": member,
        "stories": visible_stories(request.user).filter(user=member)[:6],
        "follower_count": member.follower_set.count(),
        "following_count": member.following_set.count(),
        "is_following": request.user.is_authenticated and Follow.objects.filter(
            follower=request.user, following=member,
        ).exists(),
        "i_blocked": request.user.is_authenticated and Block.objects.filter(
            blocker=request.user, blocked=member,
        ).exists(),
        "learner": LearnerStats.objects.filter(user=member).first(),
        "lessons_done": member.lesson_progress.filter(completed_at__isnull=False).count(),
    })


@login_required
def profile_update(request, pk):
    profile = get_object_or_404(CulturalProfile, pk=pk)

    if not is_owner_or_moderator(request.user, profile):
        messages.error(request, "You can only edit your own profile.")
        return redirect("profile_detail", pk=profile.pk)

    if request.method == "POST":
        form = CulturalProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated.")
            return redirect("profile_detail", pk=profile.pk)
        messages.error(request, "Please fix the errors below.")
    else:
        form = CulturalProfileForm(instance=profile)

    return render(request, "culture/profile_form.html", {
        "form": form, "action": "Update", "owner": profile.user,
    })


@login_required
def profile_delete(request, pk):
    profile = get_object_or_404(CulturalProfile, pk=pk)

    if not is_owner_or_moderator(request.user, profile):
        messages.error(request, "You can only delete your own profile.")
        return redirect("profile_detail", pk=profile.pk)

    if request.method == "POST":
        profile.delete()
        messages.info(request, "Profile deleted.")
        return redirect("home")

    return render(request, "culture/profile_delete.html", {"profile": profile})


# Cultural stories

def story_list(request):
    stories = visible_stories(request.user)
    filters = {
        key: request.GET.get(key, "").strip()
        for key in ("q", "category", "country", "tag", "sort")
    }
    if filters["q"]:
        stories = stories.filter(
            Q(title__icontains=filters["q"]) | Q(content__icontains=filters["q"])
        )
    if filters["category"]:
        stories = stories.filter(category=filters["category"])
    if filters["country"]:
        stories = stories.filter(country__slug=filters["country"])
    if filters["tag"]:
        stories = stories.filter(tags__slug=filters["tag"])
    if filters["sort"] == "popular":
        stories = stories.order_by("-like_count", "-views", "-created_at")

    return render(request, "culture/story_list.html", {
        "page": page_of(request, stories, 9),
        "filters": filters,
        "categories": CulturalStory.CATEGORY_CHOICES,
        "countries": Country.objects.all(),
        "active_tag": Tag.objects.filter(slug=filters["tag"]).first() if filters["tag"] else None,
    })


def story_detail(request, pk):
    story = get_object_or_404(
        CulturalStory.objects.visible_to(request.user).select_related(
            "user__cultural_profile", "country",
        ),
        pk=pk,
    )
    seen = request.session.get("seen_stories", [])
    if story.pk not in seen:
        CulturalStory.objects.filter(pk=story.pk).update(views=F("views") + 1)
        story.views += 1
        request.session["seen_stories"] = (seen + [story.pk])[-200:]

    shown = Comment.objects.select_related("user")
    if not is_moderator(request.user):
        shown = shown.filter(is_hidden=False)
    comments = list(shown.filter(story=story))
    for comment in comments:
        comment.shown_replies = [c for c in comments if c.parent_id == comment.pk]

    signed_in = request.user.is_authenticated
    return render(request, "culture/story_detail.html", {
        "story": story,
        "comments": [c for c in comments if c.parent_id is None],
        "comment_count": len(comments),
        "like_count": story.likes.count(),
        "liked": signed_in and Like.objects.filter(user=request.user, story=story).exists(),
        "saved": signed_in and Bookmark.objects.filter(user=request.user, story=story).exists(),
        "report_reasons": Report.REASONS,
        "can_delete": is_owner_or_moderator(request.user, story),
        "can_edit": is_moderator(request.user)
        or (story.user == request.user and may_contribute(request.user)),
        "related": visible_stories(request.user)
        .filter(category=story.category, is_hidden=False).exclude(pk=story.pk)[:3],
    })


def member_stories(request, user_id):
    member = get_object_or_404(User, pk=user_id, is_active=True)
    # "member", not "user": "user" already means the person who is logged in.
    return render(request, "culture/member_stories.html", {
        "member": member,
        "stories": visible_stories(request.user).filter(user=member),
    })


def _publish_story(request, author):
    require_contributor(request.user)
    if request.method == "POST":
        form = CulturalStoryForm(request.POST, request.FILES)
        form.instance.user = author
        if form.is_valid():
            check_first(request.user, form.instance)
            story = form.save()
            messages.success(
                request, "Your story was sent. An admin will check it."
                if story.is_waiting else f"Story \u201c{story.title}\u201d was published.")
            return redirect("story_detail", pk=story.pk)
        messages.error(request, "Please fix the errors below.")
    else:
        form = CulturalStoryForm()

    return render(request, "culture/story_form.html", {
        "form": form, "action": "Create", "owner": author,
    })


@login_required
@limit("story", 10, 3600)
def story_create(request, user_id):
    """Create a story for a given member (moderators may do this for others)."""
    user_obj = get_object_or_404(User, pk=user_id)

    if not (request.user == user_obj or is_moderator(request.user)):
        messages.error(request, "You can only add stories as yourself.")
        return redirect("member_stories", user_id=user_obj.id)

    return _publish_story(request, user_obj)


@login_required
@limit("story", 10, 3600)
def my_story_create(request):
    return _publish_story(request, request.user)


@login_required
def story_update(request, pk):
    story = get_object_or_404(CulturalStory, pk=pk)

    if not is_owner_or_moderator(request.user, story):
        messages.error(request, "You can only edit your own stories.")
        return redirect("story_detail", pk=story.pk)
    if not is_moderator(request.user):
        require_contributor(request.user)  # rewriting a story is adding content

    if request.method == "POST":
        form = CulturalStoryForm(request.POST, request.FILES, instance=story)
        if form.is_valid():
            check_first(request.user, form.instance)
            form.save()
            messages.success(request, "Story updated.")
            return redirect("story_detail", pk=story.pk)
        messages.error(request, "Please fix the errors below.")
    else:
        form = CulturalStoryForm(instance=story)

    return render(request, "culture/story_form.html", {
        "form": form, "action": "Update", "owner": story.user,
    })


@login_required
def story_delete(request, pk):
    story = get_object_or_404(CulturalStory, pk=pk)

    if not is_owner_or_moderator(request.user, story):
        messages.error(request, "You can only delete your own stories.")
        return redirect("story_detail", pk=story.pk)

    if request.method == "POST":
        story.delete()
        messages.info(request, "Story deleted.")
        return redirect("story_list")

    return render(request, "culture/story_delete.html", {"story": story})


# Africa

def country_list(request):
    countries = Country.objects.annotate(
        story_count=Count("stories", filter=Q(stories__is_hidden=False)),
    ).order_by("name")
    regions = [
        (label, [c for c in countries if c.region == key])
        for key, label in Country.REGION_CHOICES
    ]
    return render(request, "culture/country_list.html", {
        "regions": [(label, items) for label, items in regions if items],
    })


def country_detail(request, slug):
    country = get_object_or_404(Country, slug=slug)
    return render(request, "culture/country_detail.html", {
        "country": country,
        "stories": visible_stories(request.user).filter(country=country)[:12],
        "events": upcoming_events().filter(country=country)[:3],
        "chapters": Lesson.objects.published().filter(country=country)
        .select_related("course").order_by("course__order", "order"),
        "media": MediaItem.objects.published().filter(country=country)
        .order_by("pk")[:12],
    })


# Events

def event_list(request):
    past = request.GET.get("past") == "1"
    if past:
        events = Event.objects.filter(is_hidden=False, starts_at__lt=timezone.now()).order_by("-starts_at")
    else:
        events = upcoming_events()
    return render(request, "culture/event_list.html", {
        "page": page_of(request, events, 10), "past": past,
    })


def event_detail(request, pk):
    events = Event.objects.all()
    if not is_moderator(request.user):
        events = events.filter(Q(is_hidden=False) | Q(created_by=request.user))
    event = get_object_or_404(events, pk=pk)
    return render(request, "culture/event_detail.html", {
        "event": event,
        "interest_count": event.interested.count(),
        "is_interested": request.user.is_authenticated
        and event.interested.filter(pk=request.user.pk).exists(),
        "can_manage": is_owner_or_moderator(request.user, event),
        "is_past": event.starts_at < timezone.now(),
    })


@login_required
@limit("event", 10, 3600)
def event_create(request):
    require_contributor(request.user)
    if request.method == "POST":
        form = EventForm(request.POST, request.FILES)
        if form.is_valid():
            event = form.save(commit=False)
            event.created_by = request.user
            check_first(request.user, event)
            event.save()
            messages.success(request, "Your event was sent. An admin will check it."
                             if event.is_waiting else "Event added.")
            return redirect(event)
        messages.error(request, "Please fix the errors below.")
    else:
        form = EventForm()
    return render(request, "culture/event_form.html", {"form": form})


@login_required
@require_POST
def event_interest(request, pk):
    event = get_object_or_404(Event, pk=pk, is_hidden=False)
    if event.interested.filter(pk=request.user.pk).exists():
        event.interested.remove(request.user)
    else:
        event.interested.add(request.user)
    return redirect(safe_next(request, event.get_absolute_url()))


@login_required
@require_POST
def event_delete(request, pk):
    event = get_object_or_404(Event, pk=pk)
    if not is_owner_or_moderator(request.user, event):
        messages.error(request, "You can only delete events you added.")
        return redirect(event)
    event.delete()
    messages.info(request, "Event deleted.")
    return redirect("event_list")


# Proverbs and search

def proverb_list(request):
    return render(request, "culture/proverb_list.html", {
        "page": page_of(request, Proverb.objects.all(), 20),
    })


def search(request):
    query = request.GET.get("q", "").strip()
    context = {"q": query}
    if query:
        context.update({
            "stories": visible_stories(request.user).filter(
                Q(title__icontains=query) | Q(content__icontains=query)
                | Q(tags__name__icontains=query)
                | Q(pk__in=CulturalStory.objects.filter(country__name__icontains=query))
            ).distinct()[:12],
            # Searching must not be a way round the members list.
            "members": User.objects.filter(is_active=True, username__icontains=query)
            .select_related("cultural_profile")[:12] if is_moderator(request.user) else [],
            "phrases": Phrase.objects.filter(lesson__status="published").filter(
                Q(kinyarwanda__icontains=query) | Q(english__icontains=query)
            ).select_related("lesson__course")[:12],
            "chapters": Lesson.objects.published().filter(
                Q(title__icontains=query) | Q(body__icontains=query)
                | Q(title_rw__icontains=query) | Q(body_rw__icontains=query)
            ).select_related("course")[:12],
            "countries": Country.objects.filter(
                Q(name__icontains=query) | Q(summary__icontains=query) | Q(culture__icontains=query)
            )[:12],
            "events": upcoming_events().filter(
                Q(title__icontains=query) | Q(location__icontains=query)
            )[:6],
        })
    return render(request, "culture/search.html", context)


# The library

def library(request):
    items = MediaItem.objects.published().select_related("country", "pillar")
    kind, country = request.GET.get("kind", ""), request.GET.get("country", "")
    if kind in dict(MediaItem.KINDS):
        items = items.filter(kind=kind)
    if country:
        items = items.filter(country__slug=country)
    return render(request, "culture/library.html", {
        "page": page_of(request, items, 12), "kind": kind, "country": country,
        "kinds": MediaItem.KINDS,
        "countries": Country.objects.filter(media__status="published").distinct(),
    })


def media_detail(request, pk):
    item = get_object_or_404(
        MediaItem.objects.visible_to(request.user).select_related("country", "pillar"), pk=pk)
    saved = (request.user.is_authenticated
             and SavedItem.objects.filter(user=request.user, item=item).exists())
    return render(request, "culture/media_detail.html", {
        "item": item, "saved": saved,
        "feedback": feedback(request.user, "library", item),
        "more": MediaItem.objects.published().filter(pillar=item.pillar)
        .exclude(pk=item.pk)[:3] if item.pillar else [],
    })


@login_required
@require_POST
def media_save(request, pk):
    item = get_object_or_404(MediaItem.objects.published(), pk=pk)
    saved, created = SavedItem.objects.get_or_create(user=request.user, item=item)
    if not created:
        saved.delete()
    return redirect(item)
