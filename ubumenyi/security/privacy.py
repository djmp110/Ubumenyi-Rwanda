"""A member's right to take a copy of their data, and to delete it."""
from django.utils import timezone


def _rows(queryset, *fields):
    return list(queryset.values(*fields))


def export(user):
    from community.models import Comment, ForumReply, ForumTopic, Message

    profile = getattr(user, "cultural_profile", None)
    stats = getattr(user, "learner_stats", None)
    return {
        "made_on": timezone.now(),
        "account": {
            "username": user.username, "email": user.email,
            "joined": user.date_joined, "last_login": user.last_login,
        },
        "profile": profile and {
            "bio": profile.bio, "region": profile.region, "languages": profile.language,
            "role": profile.get_cultural_role_display(), "country": str(profile.country or ""),
            "picture": profile.profile_picture.name if profile.profile_picture else "",
        },
        "stories": _rows(user.cultural_stories.all(), "title", "content", "created_at",
                         "image", "video"),
        "comments": _rows(Comment.objects.filter(user=user), "body", "story__title", "created_at"),
        "messages_sent": _rows(Message.objects.filter(sender=user),
                               "recipient__username", "body", "created_at"),
        "messages_received": _rows(Message.objects.filter(recipient=user),
                                   "sender__username", "body", "created_at"),
        "discussions_started": _rows(ForumTopic.objects.filter(author=user),
                                     "title", "body", "created_at"),
        "discussion_replies": _rows(ForumReply.objects.filter(author=user),
                                    "topic__title", "body", "created_at"),
        "events_added": _rows(user.events.all(), "title", "location", "starts_at"),
        "following": _rows(user.following_set.all(), "following__username", "created_at"),
        "liked_stories": _rows(user.likes.all(), "story__title", "created_at"),
        "saved_stories": _rows(user.bookmarks.all(), "story__title", "created_at"),
        "notes": _rows(user.notes.all(), "lesson__title", "body", "updated_at"),
        "saved_from_library": _rows(user.saved_items.all(), "item__title", "created_at"),
        "library_uploads": _rows(user.uploads.all(), "title", "kind", "created_at"),
        "lesson_results": _rows(user.lesson_progress.all(), "lesson__title", "best_correct",
                                "total", "completed_at"),
        "item_comments": _rows(user.item_comments.all(), "body", "media__title",
                               "lesson__title", "created_at"),
        "item_likes": _rows(user.item_likes.all(), "media__title", "lesson__title", "created_at"),
        "role": getattr(getattr(user, "membership", None), "role", ""),
        "invited_by_an_agent": bool(getattr(getattr(user, "membership", None),
                                            "invited_by_id", None)),
        "suggestions": _rows(user.suggestions.all(), "text", "created_at"),
        "points": stats.points if stats else 0,
        "certificates": _rows(user.certificates.all(), "code", "name", "pillar__title",
                              "issued_at"),
    }


def delete_account(user):
    """Remove the member, what they wrote and the files they uploaded."""
    files = []
    profile = getattr(user, "cultural_profile", None)
    if profile and profile.profile_picture:
        files.append(profile.profile_picture)
    for story in user.cultural_stories.all():
        files += [f for f in (story.image, story.video) if f]
    user.delete()
    for file in files:
        file.storage.delete(file.name)
