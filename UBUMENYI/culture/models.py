import os
from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.validators import FileExtensionValidator


def story_image_path(instance, filename):
    """Save story images under media/stories/images/<story_id>/<filename>."""
    ext = os.path.splitext(filename)[1].lower()
    return f"stories/images/{instance.pk or 'new'}/{instance.title[:30]}{ext}"


def story_video_path(instance, filename):
    """Save story videos under media/stories/videos/<story_id>/<filename>."""
    ext = os.path.splitext(filename)[1].lower()
    return f"stories/videos/{instance.pk or 'new'}/{instance.title[:30]}{ext}"


def profile_picture_path(instance, filename):
    """Save profile pictures under media/profiles/<user_id>/<filename>."""
    ext = os.path.splitext(filename)[1].lower()
    return f"profiles/{instance.user_id}/{instance.user.username}{ext}"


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
    region = models.CharField(max_length=100, blank=True)
    language = models.CharField(max_length=100, blank=True)
    cultural_role = models.CharField(
        max_length=20, choices=ROLE_CHOICES, default="learner"
    )
    joined_at = models.DateField(null=True, blank=True)

    
    profile_picture = models.ImageField(
        upload_to=profile_picture_path,
        blank=True,
        null=True,
        validators=[FileExtensionValidator(allowed_extensions=["jpg", "jpeg", "png", "webp"])],
    )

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
    content = models.TextField(max_length=5000)
    category = models.CharField(
        max_length=20, choices=CATEGORY_CHOICES, default="tradition"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    
    image = models.ImageField(
        upload_to=story_image_path,
        blank=True,
        null=True,
        validators=[FileExtensionValidator(allowed_extensions=["jpg", "jpeg", "png", "webp", "gif"])],
    )
    video = models.FileField(
        upload_to=story_video_path,
        blank=True,
        null=True,
        validators=[FileExtensionValidator(allowed_extensions=["mp4", "webm", "mov", "m4v"])],
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


@receiver(post_save, sender=User)
def create_cultural_profile(sender, instance, created, **kwargs):
    if created:
        CulturalProfile.objects.create(user=instance)