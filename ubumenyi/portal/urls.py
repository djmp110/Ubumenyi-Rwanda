from django.urls import path
from django.views.generic import RedirectView

from security.views import AdminLoginView

from . import views_manage as manage
from . import views_sounds as sounds
from . import views_user as user

urlpatterns = [
    # The user portal
    path("my/", user.home, name="dashboard"),
    path("my/library/", user.my_library, name="my_library"),
    path("my/stories/", user.my_stories, name="my_stories"),
    path("my/role/", user.choose_role, name="choose_role"),
    path("my/picture/", user.agent_picture, name="agent_picture"),
    path("my/invite/", user.agent_invite, name="agent_invite"),
    path("my/numbers/", user.site_numbers, name="site_numbers"),
    path("my/numbers/report.csv", user.site_report, name="site_report"),
    path("my/suggestions/", user.suggestions, name="suggestions"),
    path("dashboard/", RedirectView.as_view(pattern_name="dashboard")),

    # The admin portal
    path("manage/", manage.home, name="manage_home"),
    path("manage/login/", AdminLoginView.as_view(), name="admin_login"),
    path("manage/chapters/", manage.chapters, name="manage_chapters"),
    path("manage/chapters/new/", manage.chapter_edit, name="manage_chapter_new"),
    path("manage/chapters/<int:pk>/", manage.chapter_edit, name="manage_chapter_edit"),
    path("manage/chapters/<int:pk>/<str:action>/", manage.chapter_action,
         name="manage_chapter_action"),
    path("manage/library/", manage.media_list, name="manage_media"),
    path("manage/library/new/", manage.media_edit, name="manage_media_new"),
    path("manage/library/<int:pk>/", manage.media_edit, name="manage_media_edit"),
    path("manage/library/<int:pk>/<str:action>/", manage.media_action,
         name="manage_media_action"),
    path("manage/sessions/", manage.sessions, name="manage_sessions"),
    path("manage/sessions/new/", manage.session_edit, name="manage_session_new"),
    path("manage/sessions/<int:pk>/", manage.session_edit, name="manage_session_edit"),
    path("manage/sessions/<int:pk>/cancel/", manage.session_cancel,
         name="manage_session_cancel"),
    path("manage/events/", manage.events, name="manage_events"),
    path("manage/events/new/", manage.event_edit, name="manage_event_new"),
    path("manage/events/<int:pk>/", manage.event_edit, name="manage_event_edit"),
    path("manage/events/<int:pk>/toggle/", manage.event_toggle, name="manage_event_toggle"),
    path("manage/countries/", manage.countries, name="manage_countries"),
    path("manage/countries/new/", manage.country_edit, name="manage_country_new"),
    path("manage/countries/<int:pk>/", manage.country_edit, name="manage_country_edit"),
    path("manage/review/story/<int:pk>/<str:action>/", manage.story_review,
         name="manage_story_review"),
    path("manage/review/event/<int:pk>/<str:action>/", manage.event_review,
         name="manage_event_review"),
    path("manage/sounds/", sounds.sounds, name="manage_sounds"),
    path("manage/sounds/<int:pk>/", sounds.sound_record, name="manage_sound_record"),
    path("manage/proverbs/", manage.proverbs, name="manage_proverbs"),
    path("manage/proverbs/new/", manage.proverb_edit, name="manage_proverb_new"),
    path("manage/proverbs/<int:pk>/", manage.proverb_edit, name="manage_proverb_edit"),
    path("manage/reports/", manage.reports, name="manage_reports"),
    path("manage/reports/<int:pk>/<str:action>/", manage.report_action,
         name="manage_report_action"),
    path("manage/examples/", manage.examples, name="manage_examples"),
    path("manage/suggestions/", manage.suggestions, name="manage_suggestions"),
    path("manage/users/", manage.users, name="manage_users"),
    path("manage/users/<int:pk>/", manage.user_detail, name="manage_user"),
    path("manage/certificates/", manage.certificates, name="manage_certificates"),
    path("manage/certificates/<int:pk>/toggle/", manage.certificate_toggle,
         name="manage_certificate_toggle"),
    path("manage/activity/", manage.activity, name="manage_activity"),
]
