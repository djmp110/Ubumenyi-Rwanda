"""Comments and likes under a library item or a chapter."""
from culture.models import MediaItem
from learn.models import Lesson

from .models import ItemLike

# kind in the address: (what can be found, the field that points at it)
KINDS = {
    "library": (MediaItem.objects.published, "media"),
    "chapter": (Lesson.objects.published, "lesson"),
}


def feedback(user, kind, item):
    """What the page needs to show under a published item, or None."""
    if item.status != "published":
        return None
    likes = item.likes.all()
    return {
        "kind": kind, "item": item,
        "like_count": likes.count(),
        "liked": user.is_authenticated and ItemLike.objects.filter(
            user=user, **{KINDS[kind][1]: item}).exists(),
        "comments": item.comments.filter(is_hidden=False).select_related("user"),
    }
