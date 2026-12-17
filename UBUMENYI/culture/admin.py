from django.contrib import admin
from django.utils.html import format_html
from .models import CulturalProfile, CulturalStory


@admin.register(CulturalProfile)
class CulturalProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "cultural_role", "region", "language", "picture_preview")
    list_filter = ("cultural_role", "region")
    search_fields = ("user__username", "region", "language")

    def picture_preview(self, obj):
        if obj.profile_picture:
            return format_html(
                '<img src="{}" style="height:40px;border-radius:50%;" />',
                obj.profile_picture.url,
            )
        return "—"
    picture_preview.short_description = "Picture"


@admin.register(CulturalStory)
class CulturalStoryAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "category", "created_at", "has_media")
    list_filter = ("category", "created_at")
    search_fields = ("title", "content")

    def has_media(self, obj):
        badges = []
        if obj.image:
            badges.append("🖼")
        if obj.video:
            badges.append("🎬")
        return " ".join(badges) or "—"
    has_media.short_description = "Media"