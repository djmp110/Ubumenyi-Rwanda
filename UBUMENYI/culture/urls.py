from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # --- Home ---
    path("", views.home, name="home"),

    # --- Auth ---
    path("signup/", views.signup, name="signup"),
    path("login/", auth_views.LoginView.as_view(
        template_name="culture/login.html",
        redirect_authenticated_user=True,
    ), name="login"),
    path("logout/", views.logout_view, name="logout"),

    # --- Members ---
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

    # --- Cultural Stories (ForeignKey) ---
    path("stories/",
         views.story_list, name="story_list"),
    path("stories/add/",
         views.my_story_create, name="my_story_create"),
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
]