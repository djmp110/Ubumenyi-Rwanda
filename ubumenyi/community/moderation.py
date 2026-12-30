"""What a moderator can do with a report. Used by the admin portal and by /admin/."""
from culture.models import CulturalStory
from security import audit

from .models import Comment, ForumReply, ForumTopic, ItemComment, Message


def targets(report):
    return ((CulturalStory, report.story_id), (Comment, report.comment_id),
            (ForumTopic, report.topic_id), (ForumReply, report.reply_id),
            (Message, report.message_id), (ItemComment, report.item_comment_id))


def hide(request, report):
    for model, pk in targets(report):
        if pk:
            model.objects.filter(pk=pk).update(is_hidden=True)
            audit.log(request, "content_hidden", f"{model._meta.verbose_name} {pk}")
    dismiss(report)


def dismiss(report):
    report.resolved = True
    report.save(update_fields=["resolved"])
