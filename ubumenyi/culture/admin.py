from django.contrib import admin
from django.utils.html import format_html

from .models import Country, CulturalProfile, CulturalStory, Event, Proverb, Tag


@admin.register(CulturalProfile)
class CulturalProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "cultural_role", "region", "language", "picture_preview")
    list_filter = ("cultural_role", "region")
    search_fields = ("user__username", "region", "language")

    @admin.display(description="Picture")
    def picture_preview(self, obj):
        if obj.profile_picture:
            return format_html(
                '<img src="{}" height="40" width="40" alt="" />',
                obj.profile_picture.url,
            )
        return "-"


@admin.register(CulturalStory)
class CulturalStoryAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "category", "country", "created_at", "is_hidden", "has_media")
    list_filter = ("category", "is_hidden", "country", "created_at")
    search_fields = ("title", "content")
    filter_horizontal = ("tags",)

    @admin.display(description="Media")
    def has_media(self, obj):
        kinds = [name for name, file in (("image", obj.image), ("video", obj.video)) if file]
        return ", ".join(kinds) or "-"


@admin.register(Country)
class CountryAdmin(admin.ModelAdmin):
    list_display = ("name", "region", "capital")
    list_filter = ("region",)
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Proverb)
class ProverbAdmin(admin.ModelAdmin):
    list_display = ("text", "translation", "language")
    search_fields = ("text", "translation")


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("title", "location", "starts_at", "created_by", "is_hidden")
    list_filter = ("is_hidden", "country")
    search_fields = ("title", "location")
