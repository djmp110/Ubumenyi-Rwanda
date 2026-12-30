"""What each role is here to do. Each portal shows this list first."""
from django.contrib.auth.models import User
from django.urls import reverse

from community.models import Report
from culture.models import CulturalStory, Event, MediaItem
from learn.models import Lesson

from .models import Membership
from .roles import role_key

INTROS = {
    "student": "You are here to learn: read, listen, take quizzes, comment and like.",
    "teacher": "You are here to teach: write lessons, record words and hold live sessions.",
    "agent": "You are here to bring people in and share what is happening.",
    "shareholder": "You are here to follow how the platform grows and to send ideas.",
    "admin": "You are here to check what others send and to keep the community safe.",
    "owner": "You are here to look after accounts, roles and security.",
}


def task(title, text, address, count=0):
    return {"title": title, "text": text, "url": address, "count": count}


def waiting_work():
    """Everything an admin still has to say yes or no to."""
    return (Lesson.objects.filter(status="submitted").count()
            + MediaItem.objects.filter(status="submitted").count()
            + CulturalStory.objects.filter(is_waiting=True).count()
            + Event.objects.filter(is_waiting=True).count())


def role_requests():
    """Confirmed accounts that wait for the owner to say yes or no."""
    return User.objects.filter(is_active=True).exclude(membership__wanted="").filter(
        membership__isnull=False)


def role_of_page(user):
    return "owner" if user.is_superuser else role_key(user)


def tasks_for(user, next_chapter=None):
    role = role_of_page(user)
    if role == "teacher":
        return [
            task("Write a chapter", "A lesson with words and a short quiz.",
                 reverse("manage_chapter_new")),
            task("Record word sounds", "Say each Kinyarwanda word for learners.",
                 reverse("manage_sounds")),
            task("Add to the library", "A picture, video, sound or book.",
                 reverse("manage_media_new")),
            task("Plan a live session", "Choose a day and a meeting link.",
                 reverse("manage_session_new")),
        ]
    if role == "agent":
        return [
            task("Invite people", "Share your own link and see how many joined.",
                 reverse("agent_invite")),
            task("Add a story", "A story from your community.", reverse("my_story_create")),
            task("Add a picture", "A picture for the library.", reverse("agent_picture")),
            task("Add an event", "Tell members what is coming.", reverse("event_create")),
        ]
    if role == "shareholder":
        return [
            task("See site numbers", "Members, lessons and activity.", reverse("site_numbers")),
            task("Download a report", "The same numbers as a spreadsheet file.",
                 reverse("site_report")),
            task("Send a suggestion", "The admins read every one.", reverse("suggestions")),
        ]
    review = reverse("manage_home") + "#review"
    if role == "admin":
        return [
            task("Check waiting work", "Publish it or send it back.", review, waiting_work()),
            task("Handle reports", "Comments and posts that members reported.",
                 reverse("manage_reports"), Report.objects.filter(resolved=False).count()),
            task("See members", "Who has joined, and their roles.", reverse("member_list")),
            task("Read suggestions", "Ideas sent by shareholders.",
                 reverse("manage_suggestions")),
        ]
    if role == "owner":
        return [
            task("Answer role requests", "Say yes or no to each person.",
                 reverse("manage_users") + "?asked=1", role_requests().count()),
            task("Manage accounts", "Roles, blocking and two-step login.",
                 reverse("manage_users")),
            task("Read the activity record", "Logins and every security action.",
                 reverse("manage_activity")),
            task("Check waiting work", "Publish it or send it back.", review, waiting_work()),
        ]
    words = "Continue learning" if next_chapter else "Start a lesson"
    return [
        task(words, next_chapter.title if next_chapter else "Pick a path and begin.",
             next_chapter.get_absolute_url() if next_chapter else reverse("learn_home")),
        task("Practise Ikeshamvugo", "The respectful words, with sound.",
             reverse("ikeshamvugo")),
        task("Comment and like", "Say what you think in the library.", reverse("library")),
        task("Join a live session", "Meet teachers and other learners.",
             reverse("live_session_list")),
    ]
