from django.contrib import admin

from culture.models import CulturalStory
from security import audit

from .models import Comment, ForumReply, ForumTopic, Message, Report


@admin.action(description="Hide what was reported", permissions=["change"])
def hide_reported_content(modeladmin, request, queryset):
    for report in queryset:
        for model, pk in ((CulturalStory, report.story_id), (Comment, report.comment_id),
                          (ForumTopic, report.topic_id), (ForumReply, report.reply_id),
                          (Message, report.message_id)):
            if pk:
                model.objects.filter(pk=pk).update(is_hidden=True)
                audit.log(request, "content_hidden", f"{model._meta.verbose_name} {pk}")
    queryset.update(resolved=True)


@admin.action(description="Dismiss: nothing is wrong", permissions=["change"])
def dismiss_reports(modeladmin, request, queryset):
    queryset.update(resolved=True)


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    """Private messages are not listed in the admin. Only a reported one is shown here."""

    list_display = ("__str__", "reason", "reporter", "created_at", "resolved")
    list_filter = ("resolved", "reason")
    actions = [hide_reported_content, dismiss_reports]
    fields = ("reporter", "reason", "details", "created_at", "story", "comment", "topic",
              "reply", "reported_message", "resolved")
    readonly_fields = ("reporter", "reason", "details", "created_at", "story", "comment",
                       "topic", "reply", "reported_message")

    def has_add_permission(self, request):
        return False

    @admin.display(description="Reported private message")
    def reported_message(self, report):
        if not report.message:
            return "-"
        return f"From {report.message.sender.username}: {report.message.body}"


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("__str__", "story", "created_at", "is_hidden")
    list_filter = ("is_hidden",)
    search_fields = ("body", "user__username")


@admin.register(ForumTopic)
class ForumTopicAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "created_at", "is_hidden", "is_locked")
    list_filter = ("is_hidden", "is_locked", "pillar")
    search_fields = ("title", "body")


@admin.register(ForumReply)
class ForumReplyAdmin(admin.ModelAdmin):
    list_display = ("__str__", "topic", "created_at", "is_hidden")
    list_filter = ("is_hidden",)
    search_fields = ("body",)
