from django.contrib import admin
from .models import CulturalProfile, CulturalStory


@admin.register(CulturalProfile)
class CulturalProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "cultural_role", "region", "language")
    list_filter = ("cultural_role", "region")
    search_fields = ("user__username", "region", "language")


@admin.register(CulturalStory)
class CulturalStoryAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "category", "created_at")
    list_filter = ("category", "created_at")
    search_fields = ("title", "content")