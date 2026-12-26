from django.contrib import admin
from django.utils import timezone

from security import audit

from .models import (
    Certificate, Course, LearnerStats, Lesson, LiveSession, Phrase, Pillar, Question,
)


def may_publish(request):
    return request.user.has_perm("learn.publish_lesson")


class LessonInline(admin.TabularInline):
    model = Lesson
    fields = ("title", "slug", "order", "status")
    readonly_fields = ("status",)
    prepopulated_fields = {"slug": ("title",)}
    extra = 0
    show_change_link = True


class PhraseInline(admin.TabularInline):
    model = Phrase
    extra = 0


class QuestionInline(admin.StackedInline):
    model = Question
    extra = 0


@admin.register(Pillar)
class PillarAdmin(admin.ModelAdmin):
    list_display = ("title", "title_rw", "order")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("title", "pillar", "subject", "order")
    list_filter = ("pillar", "subject")
    prepopulated_fields = {"slug": ("title",)}
    inlines = [LessonInline]


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    """Teachers write drafts. Only someone who may publish can make them public."""

    list_display = ("title", "course", "status", "author", "published_at")
    list_filter = ("status", "course__pillar", "course")
    search_fields = ("title", "body")
    prepopulated_fields = {"slug": ("title",)}
    inlines = [PhraseInline, QuestionInline]
    actions = ["publish", "unpublish"]
    fieldsets = (
        (None, {"fields": ("course", "title", "slug", "order", "status")}),
        ("Text", {"fields": ("intro", "body", "title_rw", "body_rw", "tip", "sources")}),
        ("Book, audio and video", {"fields": ("book", "audio", "video")}),
        ("Review", {"fields": ("author", "reviewed_by", "published_at")}),
    )
    readonly_fields = ("author", "reviewed_by", "published_at")

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return queryset if may_publish(request) else queryset.filter(author=request.user)

    def _locked(self, request, obj):
        """A published chapter changes only through someone who may publish."""
        return obj is not None and obj.status == "published" and not may_publish(request)

    def has_change_permission(self, request, obj=None):
        return not self._locked(request, obj) and super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return not self._locked(request, obj) and super().has_delete_permission(request, obj)

    def formfield_for_choice_field(self, db_field, request, **kwargs):
        if db_field.name == "status" and not may_publish(request):
            kwargs["choices"] = [c for c in Lesson.STATUSES if c[0] != "published"]
        return super().formfield_for_choice_field(db_field, request, **kwargs)

    def save_model(self, request, obj, form, change):
        if not change:
            obj.author = request.user
        if "status" in form.changed_data or not change:
            if obj.status == "published":
                obj.reviewed_by = request.user
                obj.published_at = timezone.now()
                audit.log(request, "chapter_published", obj.title)
            elif change and form.initial.get("status") == "published":
                audit.log(request, "chapter_unpublished", obj.title)
        super().save_model(request, obj, form, change)

    def has_publish_permission(self, request):
        return may_publish(request)

    @admin.action(description="Publish the selected chapters", permissions=["publish"])
    def publish(self, request, queryset):
        for lesson in queryset.exclude(status="published"):
            lesson.status, lesson.reviewed_by = "published", request.user
            lesson.published_at = timezone.now()
            lesson.save(update_fields=["status", "reviewed_by", "published_at"])
            audit.log(request, "chapter_published", lesson.title)

    @admin.action(description="Take the selected chapters off the site", permissions=["publish"])
    def unpublish(self, request, queryset):
        for lesson in queryset.filter(status="published"):
            lesson.status = "draft"
            lesson.save(update_fields=["status"])
            audit.log(request, "chapter_unpublished", lesson.title)


@admin.register(LiveSession)
class LiveSessionAdmin(admin.ModelAdmin):
    list_display = ("title", "host", "starts_at", "is_cancelled")
    list_filter = ("is_cancelled", "pillar")
    fields = ("title", "description", "pillar", "starts_at", "duration_minutes", "location",
              "join_url", "is_cancelled", "host")
    readonly_fields = ("host",)

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        if request.user.has_perm("learn.delete_livesession"):
            return queryset
        return queryset.filter(host=request.user)  # a teacher manages their own sessions

    def save_model(self, request, obj, form, change):
        if not change:
            obj.host = request.user
        super().save_model(request, obj, form, change)


@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    """Certificates are earned, not typed in. They can only be cancelled."""

    list_display = ("code", "name", "user", "pillar", "issued_at", "revoked")
    list_filter = ("pillar", "revoked")
    search_fields = ("code", "name", "user__username")
    readonly_fields = ("user", "pillar", "name", "code", "issued_at")

    def has_add_permission(self, request):
        return False

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if "revoked" in form.changed_data:
            audit.log(request, "certificate_cancelled" if obj.revoked else "certificate_restored",
                      obj.code)


@admin.register(LearnerStats)
class LearnerStatsAdmin(admin.ModelAdmin):
    list_display = ("user", "points", "streak", "last_active")
