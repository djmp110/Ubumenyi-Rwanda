from django.urls import path

from . import views

urlpatterns = [
    path("stories/<int:pk>/like/", views.story_like, name="story_like"),
    path("stories/<int:pk>/save/", views.story_bookmark, name="story_bookmark"),
    path("stories/<int:pk>/comment/", views.comment_create, name="comment_create"),
    path("stories/<int:pk>/report/", views.report_story, name="report_story"),
    path("comments/<int:pk>/delete/", views.comment_delete, name="comment_delete"),
    path("react/<str:kind>/<int:pk>/like/", views.item_like, name="item_like"),
    path("react/<str:kind>/<int:pk>/comment/", views.item_comment, name="item_comment"),
    path("react/comments/<int:pk>/delete/", views.item_comment_delete,
         name="item_comment_delete"),
    path("react/comments/<int:pk>/report/", views.report_item_comment,
         name="report_item_comment"),
    path("comments/<int:pk>/report/", views.report_comment, name="report_comment"),
    path("members/<int:user_id>/follow/", views.follow_toggle, name="follow_toggle"),
    path("saved/", views.saved_stories, name="saved_stories"),
    path("notifications/", views.notification_list, name="notification_list"),
    path("messages/", views.inbox, name="inbox"),
    path("messages/<int:user_id>/", views.conversation, name="conversation"),
    path("messages/report/<int:pk>/", views.report_message, name="report_message"),
    path("members/<int:user_id>/block/", views.block_toggle, name="block_toggle"),
    path("blocked/", views.blocked_list, name="blocked_list"),
    path("forum/", views.forum_list, name="forum_list"),
    path("forum/new/", views.forum_new, name="forum_new"),
    path("forum/<int:pk>/", views.forum_topic, name="forum_topic"),
    path("forum/<int:pk>/reply/", views.forum_reply, name="forum_reply"),
    path("forum/<int:pk>/delete/", views.forum_delete, name="forum_delete"),
    path("forum/<int:pk>/report/", views.report_topic, name="report_topic"),
    path("forum/replies/<int:pk>/report/", views.report_reply, name="report_reply"),
]
