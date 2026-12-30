from django.urls import path

from . import views

urlpatterns = [
    # Home
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("search/", views.search, name="search"),

    # Accounts (sign-up, login and passwords are in security/urls.py)
    path("logout/", views.logout_view, name="logout"),

    # Members
    path("members/", views.member_list, name="member_list"),
    path("members/<int:user_id>/stories/", views.member_stories, name="member_stories"),
    path("members/<int:user_id>/stories/add/", views.story_create, name="story_create"),

    # Cultural profiles
    path("profile/create/<int:user_id>/", views.profile_create, name="profile_create"),
    path("profile/<int:pk>/", views.profile_detail, name="profile_detail"),
    path("profile/<int:pk>/update/", views.profile_update, name="profile_update"),
    path("profile/<int:pk>/delete/", views.profile_delete, name="profile_delete"),

    # Cultural stories
    path("stories/", views.story_list, name="story_list"),
    path("stories/add/", views.my_story_create, name="my_story_create"),
    path("stories/<int:pk>/", views.story_detail, name="story_detail"),
    path("stories/<int:pk>/update/", views.story_update, name="story_update"),
    path("stories/<int:pk>/delete/", views.story_delete, name="story_delete"),

    # Africa, events, proverbs
    path("africa/", views.country_list, name="country_list"),
    path("africa/<slug:slug>/", views.country_detail, name="country_detail"),
    path("events/", views.event_list, name="event_list"),
    path("events/add/", views.event_create, name="event_create"),
    path("events/<int:pk>/", views.event_detail, name="event_detail"),
    path("events/<int:pk>/interest/", views.event_interest, name="event_interest"),
    path("events/<int:pk>/delete/", views.event_delete, name="event_delete"),
    path("proverbs/", views.proverb_list, name="proverb_list"),

    # The culture library: pictures, videos, sounds and books
    path("library/", views.library, name="library"),
    path("library/<int:pk>/", views.media_detail, name="media_detail"),
    path("library/<int:pk>/save/", views.media_save, name="media_save"),
]
