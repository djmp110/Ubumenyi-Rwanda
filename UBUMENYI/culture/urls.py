from django.urls import path
from . import views

urlpatterns = [
    # --- Home & Members ---
    path("", views.home, name="home"),
    path("members/", views.member_list, name="member_list"),

    # --- Cultural Profile (OneToOne) ---
    path("profile/create/<int:user_id>/",
         views.profile_create, name="profile_create"),
    path("profile/<int:pk>/",
         views.profile_detail, name="profile_detail"),
    path("profile/<int:pk>/update/",
         views.profile_update, name="profile_update"),
    path("profile/<int:pk>/delete/",
         views.profile_delete, name="profile_delete"),

    # --- Cultural Posts (ForeignKey to User) ---
    path("stories/",
         views.story_list, name="story_list"),
    path("stories/<int:pk>/",
         views.story_detail, name="story_detail"),
    path("members/<int:user_id>/stories/",
         views.member_stories, name="member_stories"),
    path("members/<int:user_id>/stories/add/",
         views.story_create, name="story_create"),
    path("stories/<int:pk>/update/",
         views.story_update, name="story_update"),
    path("stories/<int:pk>/delete/",
         views.story_delete, name="story_delete"),
    path("stories/add/", views.my_story_create, name="my_story_create"),
]