from .models import Message, Notification


def unread_counts(request):
    if not request.user.is_authenticated:
        return {}
    return {
        "unread_notifications": Notification.objects.filter(
            recipient=request.user, is_read=False,
        ).count(),
        "unread_messages": Message.objects.filter(
            recipient=request.user, read_at__isnull=True, is_hidden=False,
        ).count(),
    }
