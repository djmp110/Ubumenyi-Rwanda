from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver


class CulturalProfile(models.Model):
    ROLE_CHOICES = [
        ("storyteller", "Storyteller (Umucuranzi w'inkuru)"),
        ("artisan", "Artisan (Umukora w'ubugeni)"),
        ("dancer", "Dancer (Umuhamya w'imbyino)"),
        ("singer", "Singer (Umuragi w'indirimbo)"),
        ("elder", "Elder (Umukuru w'umuryango)"),
        ("learner", "Learner (Umunyeshuri w'umuco)"),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="cultural_profile",
    )
    bio = models.TextField(max_length=600, blank=True)
    region = models.CharField(max_length=100, blank=True)        # e.g. Northern, Southern
    language = models.CharField(max_length=100, blank=True)      # e.g. Kinyarwanda
    cultural_role = models.CharField(
        max_length=20, choices=ROLE_CHOICES, default="learner"
    )
    joined_at = models.DateField(null=True, blank=True)

    def __str__(self):
        return f"Cultural profile of {self.user.username}"


class CulturalStory(models.Model):
    CATEGORY_CHOICES = [
        ("tradition", "Tradition (Umugenzo)"),
        ("proverb", "Proverb (Umugani)"),
        ("song", "Song (Indirimbo)"),
        ("craft", "Craft (Ubugeni)"),
        ("history", "History (Amateka)"),
        ("language", "Language (Ururimi)"),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="cultural_stories",
    )
    title = models.CharField(max_length=200)
    # Inside CulturalStory
    content = models.TextField(max_length=5000)
    category = models.CharField(
        max_length=20, choices=CATEGORY_CHOICES, default="tradition"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


@receiver(post_save, sender=User)
def create_cultural_profile(sender, instance, created, **kwargs):
    if created:
        CulturalProfile.objects.create(user=instance)
