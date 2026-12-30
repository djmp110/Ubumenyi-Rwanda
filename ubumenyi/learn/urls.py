from django.urls import path

from . import views

urlpatterns = [
    path("", views.learn_home, name="learn_home"),
    path("dictionary/", views.dictionary, name="dictionary"),
    path("ikeshamvugo/", views.ikeshamvugo, name="ikeshamvugo"),
    path("leaderboard/", views.leaderboard, name="leaderboard"),
    path("progress/", views.my_progress, name="my_progress"),
    path("<slug:course_slug>/", views.course_detail, name="course_detail"),
    path("<slug:course_slug>/<slug:lesson_slug>/", views.lesson_detail, name="lesson_detail"),
    path("<slug:course_slug>/<slug:lesson_slug>/quiz/", views.lesson_quiz, name="lesson_quiz"),
    path("<slug:course_slug>/<slug:lesson_slug>/cards/", views.lesson_flashcards, name="lesson_flashcards"),
]
