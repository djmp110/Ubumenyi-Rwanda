"""The site in numbers. Counts only: nobody's name is in them."""
from datetime import timedelta

from django.contrib.auth.models import User
from django.utils import timezone

from culture.models import Country, CulturalStory, Event, MediaItem, Proverb
from learn.models import Certificate, Lesson, LessonProgress, LiveSession
from portal.sample_content import ACCOUNT


def people():
    """Everyone who can use the site. The account that holds the examples is not a person."""
    return User.objects.filter(is_active=True).exclude(
        username=ACCOUNT, password__startswith="!")


def site_numbers():
    everyone = people()
    members = everyone.filter(is_staff=False)
    agents = members.filter(membership__role="agent")
    shareholders = members.filter(membership__role="shareholder")
    month_ago = timezone.now() - timedelta(days=30)
    return [
        ("People with an account", everyone.count()),
        ("Joined in the last 30 days", everyone.filter(date_joined__gte=month_ago).count()),
        ("Students", members.count() - agents.count() - shareholders.count()),
        ("Teachers", everyone.filter(groups__name="Teacher").count()),
        ("Agents", agents.count()),
        ("Shareholders", shareholders.count()),
        ("Admins", everyone.filter(groups__name="Content admin").count()),
        ("Published chapters", Lesson.objects.published().count()),
        ("Library items", MediaItem.objects.published().count()),
        ("Stories", CulturalStory.objects.filter(is_hidden=False).count()),
        ("Events", Event.objects.filter(is_hidden=False).count()),
        ("Proverbs", Proverb.objects.count()),
        ("Countries", Country.objects.count()),
        ("Live sessions", LiveSession.objects.filter(is_cancelled=False).count()),
        ("Chapter quizzes passed",
         LessonProgress.objects.filter(completed_at__isnull=False).count()),
        ("Certificates earned", Certificate.objects.filter(revoked=False).count()),
    ]
