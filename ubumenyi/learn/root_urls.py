from django.urls import path

from . import views

urlpatterns = [
    path("dashboard/", views.dashboard, name="dashboard"),
    path("pillars/<slug:slug>/", views.pillar_detail, name="pillar_detail"),
    path("notes/", views.note_list, name="note_list"),
    path("notes/<int:pk>/", views.note_save, name="note_save"),
    path("certificates/", views.certificate_check, name="certificate_check"),
    path("certificates/claim/<slug:slug>/", views.certificate_claim, name="certificate_claim"),
    path("certificates/<str:code>/", views.certificate_verify, name="certificate_verify"),
    path("live/", views.live_session_list, name="live_session_list"),
    path("live/<int:pk>/", views.live_session_detail, name="live_session_detail"),
    path("live/<int:pk>/register/", views.live_session_register, name="live_session_register"),
    path("offline/", views.offline_page, name="offline_page"),
    path("offline/chapter/<int:pk>/", views.offline_lesson, name="offline_lesson"),
    path("sw.js", views.service_worker, name="service_worker"),
    path("manifest.webmanifest", views.manifest, name="manifest"),
]
