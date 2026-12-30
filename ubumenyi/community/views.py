from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from culture.models import CulturalStory
from learn.models import Pillar
from security.ratelimit import limit
from security.roles import is_moderator

from .feedback import KINDS
from .forms import CommentForm, MessageForm, ReplyForm, ReportForm, TopicForm
from .models import (
    Block, Bookmark, Comment, Follow, ForumReply, ForumTopic, ItemComment, ItemLike, Like,
    Message, Notification, Report,
)
from .utils import is_blocked, notify, safe_next


def _visible_story(request, pk):
    return get_object_or_404(CulturalStory.objects.visible_to(request.user), pk=pk)


def _toggle(model, **fields):
    """Create the row, or remove it if it is already there. True if created."""
    row, created = model.objects.get_or_create(**fields)
    if not created:
        row.delete()
    return created


# Likes and saved stories

@login_required
@require_POST
def story_like(request, pk):
    story = _visible_story(request, pk)
    if _toggle(Like, user=request.user, story=story):
        notify(story.user, request.user, "like", story)
    return redirect(safe_next(request, story.get_absolute_url()))


@login_required
@require_POST
def story_bookmark(request, pk):
    story = _visible_story(request, pk)
    _toggle(Bookmark, user=request.user, story=story)
    return redirect(safe_next(request, story.get_absolute_url()))


@login_required
def saved_stories(request):
    stories = (
        CulturalStory.objects.visible_to(request.user)
        .for_cards()
        .filter(pk__in=request.user.bookmarks.values("story_id"))
    )
    return render(request, "community/saved_stories.html", {"stories": stories})


# Comments

@login_required
@require_POST
@limit("comment", 10, 60)
def comment_create(request, pk):
    story = _visible_story(request, pk)
    if is_blocked(request.user, story.user):
        messages.error(request, "You cannot comment on this story.")
        return redirect(story)
    form = CommentForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Write something before you post a comment.")
        return redirect(story.get_absolute_url() + "#comments")

    comment = form.save(commit=False)
    comment.story = story
    comment.user = request.user
    parent_id = request.POST.get("parent", "")
    if parent_id.isdigit():
        parent = Comment.objects.filter(pk=parent_id, story=story, is_hidden=False).first()
        if parent and is_blocked(request.user, parent.user):
            messages.error(request, "You cannot reply to this member.")
            return redirect(story)
        if parent:
            comment.parent = parent.parent or parent  # replies are one level deep
    comment.save()

    if comment.parent:
        notify(comment.parent.user, request.user, "reply", story)
    if not comment.parent or comment.parent.user != story.user:
        notify(story.user, request.user, "comment", story)
    return redirect(story.get_absolute_url() + f"#comment-{comment.pk}")


@login_required
@require_POST
def comment_delete(request, pk):
    comment = get_object_or_404(Comment.objects.select_related("story"), pk=pk)
    story = comment.story
    if request.user in (comment.user, story.user) or is_moderator(request.user):
        comment.delete()
        messages.info(request, "Comment deleted.")
    else:
        messages.error(request, "You cannot delete this comment.")
    return redirect(story.get_absolute_url() + "#comments")


# Likes and comments on library items and chapters

def _item(kind, pk):
    if kind not in KINDS:
        raise Http404
    published, field = KINDS[kind]
    return {field: get_object_or_404(published(), pk=pk)}


def _under(target):
    """Back to the place on the page where comments are."""
    thing = next(iter(target.values()))
    return redirect(thing.get_absolute_url() + "#comments")


@login_required
@require_POST
def item_like(request, kind, pk):
    target = _item(kind, pk)
    _toggle(ItemLike, user=request.user, **target)
    return _under(target)


@login_required
@require_POST
@limit("comment", 10, 60)
def item_comment(request, kind, pk):
    target = _item(kind, pk)
    body = request.POST.get("body", "").strip()[:1000]
    if body:
        ItemComment.objects.create(user=request.user, body=body, **target)
    else:
        messages.error(request, "Write something before you post a comment.")
    return _under(target)


@login_required
@require_POST
def item_comment_delete(request, pk):
    comment = get_object_or_404(ItemComment.objects.select_related("media", "lesson"), pk=pk)
    back = comment.target.get_absolute_url() + "#comments"
    if comment.user == request.user or is_moderator(request.user):
        comment.delete()
        messages.info(request, "Comment deleted.")
    else:
        messages.error(request, "You cannot delete this comment.")
    return redirect(back)


@login_required
@limit("report", 10, 3600)
def report_item_comment(request, pk):
    comment = get_object_or_404(
        ItemComment.objects.select_related("user", "media", "lesson"), pk=pk, is_hidden=False)
    return _report(request, comment.target.get_absolute_url(),
                   f"a comment by {comment.user.username}", item_comment=comment)


# Following and notifications

@login_required
@require_POST
@limit("follow", 30, 60)
def follow_toggle(request, user_id):
    member = get_object_or_404(User, pk=user_id, is_active=True)
    if member == request.user:
        messages.error(request, "You cannot follow yourself.")
    elif is_blocked(request.user, member):
        messages.error(request, "You cannot follow this member.")
    elif _toggle(Follow, follower=request.user, following=member):
        notify(member, request.user, "follow")
    fallback = f"/members/{member.pk}/stories/"
    return redirect(safe_next(request, fallback))


@login_required
def notification_list(request):
    mine = Notification.objects.filter(recipient=request.user)
    notifications = list(
        mine.select_related("actor__cultural_profile", "story", "topic")[:50])
    mine.filter(is_read=False).update(is_read=True)
    return render(request, "community/notification_list.html", {
        "notifications": notifications,
        "unread_notifications": 0,
    })


# Private messages

@login_required
def inbox(request):
    me = request.user
    threads = {}
    mine = (
        Message.objects.filter(Q(sender=me) | Q(recipient=me), is_hidden=False)
        .select_related("sender", "recipient")
        .order_by("-created_at", "-pk")
    )
    for message in mine:
        other = message.recipient if message.sender == me else message.sender
        thread = threads.setdefault(other.pk, {"other": other, "last": message, "unread": 0})
        if message.recipient == me and message.read_at is None:
            thread["unread"] += 1
    return render(request, "community/inbox.html", {"threads": list(threads.values())})


@login_required
@limit("message", 20, 60)
def conversation(request, user_id):
    other = get_object_or_404(User, pk=user_id, is_active=True)
    if other == request.user:
        messages.info(request, "Choose another member to write to.")
        return redirect("inbox")

    blocked = is_blocked(request.user, other)
    if request.method == "POST":
        form = MessageForm(request.POST)
        if blocked:
            messages.error(request, "You cannot send messages to this member.")
        elif form.is_valid():
            message = form.save(commit=False)
            message.sender = request.user
            message.recipient = other
            message.save()
            return redirect("conversation", user_id=other.pk)
    else:
        form = MessageForm()

    Message.objects.filter(
        sender=other, recipient=request.user, read_at__isnull=True,
    ).update(read_at=timezone.now())
    history = Message.objects.filter(
        Q(sender=request.user, recipient=other) | Q(sender=other, recipient=request.user),
        is_hidden=False,
    ).select_related("sender")
    return render(request, "community/conversation.html", {
        "other": other, "history": history, "form": form, "blocked": blocked,
        "i_blocked": Block.objects.filter(blocker=request.user, blocked=other).exists(),
    })


# Reports

def _report(request, back, about, **target):
    """Save a report about one thing: a story, comment, discussion, reply or message."""
    if request.method == "POST":
        form = ReportForm(request.POST)
        if form.is_valid():
            Report.objects.get_or_create(
                reporter=request.user, resolved=False, defaults=form.cleaned_data, **target)
            messages.success(request, "Thank you. A moderator will look at your report.")
            return redirect(back)
    else:
        form = ReportForm()
    return render(request, "community/report_form.html", {
        "form": form, "back": back, "about": about,
    })


@login_required
@limit("report", 10, 3600)
def report_story(request, pk):
    story = _visible_story(request, pk)
    return _report(request, story.get_absolute_url(), f"the story \u201c{story.title}\u201d",
                   story=story)


@login_required
@limit("report", 10, 3600)
def report_comment(request, pk):
    comment = get_object_or_404(Comment.objects.select_related("story"), pk=pk, is_hidden=False)
    _visible_story(request, comment.story_id)
    return _report(request, comment.story.get_absolute_url(),
                   f"a comment by {comment.user.username}", comment=comment)


@login_required
@limit("report", 10, 3600)
def report_topic(request, pk):
    topic = get_object_or_404(ForumTopic, pk=pk, is_hidden=False)
    return _report(request, topic.get_absolute_url(), f"the discussion \u201c{topic.title}\u201d",
                   topic=topic)


@login_required
@limit("report", 10, 3600)
def report_reply(request, pk):
    reply = get_object_or_404(
        ForumReply.objects.select_related("topic", "author"),
        pk=pk, is_hidden=False, topic__is_hidden=False)
    return _report(request, reply.topic.get_absolute_url(),
                   f"a reply by {reply.author.username}", reply=reply)


@login_required
@limit("report", 10, 3600)
def report_message(request, pk):
    # Only the person who received a message may show it to a moderator.
    message = get_object_or_404(Message, pk=pk, recipient=request.user)
    return _report(request, f"/messages/{message.sender_id}/",
                   f"a message from {message.sender.username}", message=message)


# Blocking

@login_required
@require_POST
def block_toggle(request, user_id):
    member = get_object_or_404(User, pk=user_id)
    if member == request.user:
        messages.error(request, "You cannot block yourself.")
    elif _toggle(Block, blocker=request.user, blocked=member):
        Follow.objects.filter(
            Q(follower=request.user, following=member)
            | Q(follower=member, following=request.user)).delete()
        messages.info(request, f"You blocked {member.username}. They cannot contact you.")
    else:
        messages.info(request, f"You no longer block {member.username}.")
    return redirect(safe_next(request, "/blocked/"))


@login_required
def blocked_list(request):
    return render(request, "community/blocked_list.html", {
        "blocks": Block.objects.filter(blocker=request.user).select_related("blocked"),
    })


# Forum

def _topics(user):
    topics = ForumTopic.objects.select_related("author", "pillar")
    return topics if is_moderator(user) else topics.filter(is_hidden=False)


def forum_list(request):
    pillar = Pillar.objects.filter(slug=request.GET.get("pillar", "")).first()
    topics = _topics(request.user).annotate(
        reply_count=Count("replies", filter=Q(replies__is_hidden=False)),
    ).order_by("-last_activity", "-pk")
    if pillar:
        topics = topics.filter(pillar=pillar)
    return render(request, "community/forum_list.html", {
        "page": Paginator(topics, 15).get_page(request.GET.get("page")),
        "pillars": Pillar.objects.all(), "active": pillar,
    })


@login_required
@limit("topic", 5, 600)
def forum_new(request):
    form = TopicForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        topic = form.save(commit=False)
        topic.author = request.user
        topic.save()
        return redirect(topic)
    return render(request, "community/forum_form.html", {"form": form})


def forum_topic(request, pk):
    topic = get_object_or_404(_topics(request.user), pk=pk)
    replies = topic.replies.select_related("author")
    if not is_moderator(request.user):
        replies = replies.filter(is_hidden=False)
    return render(request, "community/forum_topic.html", {
        "topic": topic, "replies": replies, "form": ReplyForm(),
        "can_manage": request.user.is_authenticated
        and (request.user == topic.author or is_moderator(request.user)),
    })


@login_required
@require_POST
@limit("reply", 10, 60)
def forum_reply(request, pk):
    topic = get_object_or_404(ForumTopic, pk=pk, is_hidden=False)
    form = ReplyForm(request.POST)
    if topic.is_locked:
        messages.error(request, "This discussion is closed.")
    elif is_blocked(request.user, topic.author):
        messages.error(request, "You cannot reply to this member.")
    elif not form.is_valid():
        messages.error(request, "Write something before you post a reply.")
    else:
        reply = form.save(commit=False)
        reply.topic, reply.author = topic, request.user
        reply.save()
        ForumTopic.objects.filter(pk=topic.pk).update(last_activity=timezone.now())
        notify(topic.author, request.user, "answer", topic=topic)
    return redirect(topic)


@login_required
@require_POST
def forum_delete(request, pk):
    topic = get_object_or_404(ForumTopic, pk=pk)
    if request.user != topic.author and not is_moderator(request.user):
        messages.error(request, "You can only delete your own discussions.")
        return redirect(topic)
    topic.delete()
    messages.info(request, "Discussion deleted.")
    return redirect("forum_list")
