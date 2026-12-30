import os

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.urls import reverse

from security.roles import is_moderator
from security.uploads import (
    random_name, validate_audio, validate_pdf, validate_picture, validate_video,
)

# Rwanda first, then the countries around it.
REGION = ["rwanda", "burundi", "uganda", "tanzania", "dr-congo", "kenya"]

PICTURE_TYPES = ["jpg", "jpeg", "png", "webp"]
MEDIA_TYPES = {
    "picture": PICTURE_TYPES,
    "video": ["mp4", "webm", "mov", "m4v"],
    "audio": ["mp3", "ogg", "wav", "m4a"],
    "book": ["pdf"],
}
MEDIA_CHECKS = {
    "picture": validate_picture, "video": validate_video,
    "audio": validate_audio, "book": validate_pdf,
}


# Upload paths.
# Old migrations import these three functions by name, so keep the names.

def story_image_path(instance, filename):
    return random_name(f"stories/images/{instance.user_id}", filename)


def story_video_path(instance, filename):
    return random_name(f"stories/videos/{instance.user_id}", filename)


def profile_picture_path(instance, filename):
    return random_name(f"profiles/{instance.user_id}", filename)


def country_picture_path(instance, filename):
    return random_name("countries", filename)


def event_picture_path(instance, filename):
    return random_name("events", filename)


def library_path(instance, filename):
    return random_name("library", filename)


class Country(models.Model):
    REGION_CHOICES = [
        ("east", "East Africa"),
        ("west", "West Africa"),
        ("central", "Central Africa"),
        ("north", "North Africa"),
        ("south", "Southern Africa"),
    ]

    name = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(max_length=70, unique=True)
    region = models.CharField(max_length=10, choices=REGION_CHOICES)
    capital = models.CharField(max_length=60, blank=True)
    languages = models.CharField(max_length=200, blank=True)
    summary = models.CharField(max_length=200, blank=True, help_text="One sentence.")
    culture = models.TextField(blank=True)
    picture = models.ImageField(
        upload_to=country_picture_path, blank=True,
        validators=[FileExtensionValidator(PICTURE_TYPES)])

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "countries"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("country_detail", args=[self.slug])


class Tag(models.Model):
    name = models.CharField(max_length=40, unique=True)
    slug = models.SlugField(max_length=50, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class CulturalProfile(models.Model):
    ROLE_CHOICES = [
        ("storyteller", "Storyteller (Umubarankuru)"),
        ("artisan", "Artisan (Umunyabugeni)"),
        ("dancer", "Dancer (Umubyinnyi)"),
        ("singer", "Singer (Umuririmbyi)"),
        ("elder", "Elder (Umukuru w'umuryango)"),
        ("learner", "Learner (Umunyeshuri w'umuco)"),
    ]

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="cultural_profile",
    )
    bio = models.TextField(max_length=600, blank=True)
    region = models.CharField(max_length=100, blank=True)
    language = models.CharField(max_length=100, blank=True)
    cultural_role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="learner")
    joined_at = models.DateField(null=True, blank=True)
    profile_picture = models.ImageField(
        upload_to=profile_picture_path,
        blank=True,
        null=True,
        validators=[FileExtensionValidator(allowed_extensions=["jpg", "jpeg", "png", "webp"])],
    )
    country = models.ForeignKey(
        Country, on_delete=models.SET_NULL, null=True, blank=True, related_name="profiles",
    )

    def __str__(self):
        return f"Cultural profile of {self.user.username}"


class StoryQuerySet(models.QuerySet):
    def visible_to(self, user):
        """Hidden stories are shown only to their author and to moderators."""
        if user.is_authenticated:
            if is_moderator(user):
                return self
            return self.filter(models.Q(is_hidden=False) | models.Q(user=user))
        return self.filter(is_hidden=False)

    def for_cards(self):
        return self.select_related("user", "country").annotate(
            like_count=models.Count("likes", distinct=True),
            comment_count=models.Count(
                "comments", filter=models.Q(comments__is_hidden=False), distinct=True,
            ),
        ).order_by("-created_at", "-pk")


class CulturalStory(models.Model):
    CATEGORY_CHOICES = [
        ("tradition", "Tradition (Umugenzo)"),
        ("proverb", "Proverb (Umugani)"),
        ("song", "Song (Indirimbo)"),
        ("craft", "Craft (Ubugeni)"),
        ("history", "History (Amateka)"),
        ("language", "Language (Ururimi)"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="cultural_stories")
    title = models.CharField(max_length=200)
    content = models.TextField(max_length=5000)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default="tradition")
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
    country = models.ForeignKey(
        Country, on_delete=models.SET_NULL, null=True, blank=True, related_name="stories",
    )
    tags = models.ManyToManyField(Tag, blank=True, related_name="stories")
    views = models.PositiveIntegerField(default=0)
    is_hidden = models.BooleanField(default=False, help_text="Hidden by a moderator.")
    is_waiting = models.BooleanField(
        default=False, help_text="Sent by an agent. An admin has not checked it yet.")

    objects = StoryQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "cultural stories"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("story_detail", args=[self.pk])


class Proverb(models.Model):
    text = models.CharField(max_length=300, unique=True)
    translation = models.CharField(max_length=300)
    meaning = models.TextField(blank=True)
    language = models.CharField(max_length=40, default="Kinyarwanda")

    class Meta:
        ordering = ["pk"]

    def __str__(self):
        return self.text


class Event(models.Model):
    title = models.CharField(max_length=150)
    description = models.TextField(max_length=2000, blank=True)
    location = models.CharField(max_length=150)
    country = models.ForeignKey(
        Country, on_delete=models.SET_NULL, null=True, blank=True, related_name="events",
    )
    starts_at = models.DateTimeField()
    picture = models.ImageField(
        upload_to=event_picture_path, blank=True,
        validators=[FileExtensionValidator(PICTURE_TYPES)])
    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="events",
    )
    interested = models.ManyToManyField(User, blank=True, related_name="interested_events")
    is_hidden = models.BooleanField(default=False)
    is_waiting = models.BooleanField(
        default=False, help_text="Sent by an agent. An admin has not checked it yet.")

    class Meta:
        ordering = ["starts_at"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("event_detail", args=[self.pk])


class MediaQuerySet(models.QuerySet):
    def published(self):
        return self.filter(status="published")

    def visible_to(self, user):
        """Unpublished items are seen only by their uploader and by people who may publish."""
        if user.is_authenticated:
            if user.has_perm("culture.publish_mediaitem"):
                return self
            return self.filter(models.Q(status="published") | models.Q(author=user))
        return self.published()


class MediaItem(models.Model):
    """One picture, video, sound or book in the culture library."""

    KINDS = [("picture", "Picture"), ("video", "Video"), ("audio", "Sound"), ("book", "Book")]
    STATUSES = [("draft", "Draft"), ("submitted", "Waiting for review"),
                ("published", "Published")]

    kind = models.CharField(max_length=8, choices=KINDS)
    title = models.CharField(max_length=150)
    description = models.TextField(max_length=2000, blank=True)
    country = models.ForeignKey(
        Country, on_delete=models.SET_NULL, null=True, blank=True, related_name="media")
    pillar = models.ForeignKey(
        "learn.Pillar", on_delete=models.SET_NULL, null=True, blank=True, related_name="media")
    file = models.FileField(
        upload_to=library_path,
        help_text="Picture up to 10 MB, video 100 MB, sound 20 MB, book (PDF) 25 MB.")
    cover = models.ImageField(
        "cover picture", upload_to=library_path, blank=True,
        validators=[FileExtensionValidator(PICTURE_TYPES)],
        help_text="Shown in lists for a video, sound or book.")
    credit = models.CharField(
        "made by", max_length=200, help_text="Who made it, and may it be shared?")
    status = models.CharField(max_length=10, choices=STATUSES, default="draft")
    author = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="uploads")
    reviewed_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = MediaQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at", "-pk"]
        verbose_name = "library item"
        permissions = [("publish_mediaitem", "Can publish library items")]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("media_detail", args=[self.pk])

    @property
    def thumbnail(self):
        """The picture that stands for this item in a list, if there is one."""
        if self.cover:
            return self.cover.url
        return self.file.url if self.kind == "picture" and self.file else ""

    def clean(self):
        """The file must really be what the chosen kind says it is."""
        if not self.file or self.kind not in MEDIA_TYPES:
            return
        ending = os.path.splitext(self.file.name)[1].lower().lstrip(".")
        if ending not in MEDIA_TYPES[self.kind]:
            raise ValidationError({"file": "For this kind, use a file ending in "
                                   + ", ".join(MEDIA_TYPES[self.kind]) + "."})
        try:
            MEDIA_CHECKS[self.kind](self.file)
        except ValidationError as error:
            raise ValidationError({"file": error.messages})


class SavedItem(models.Model):
    """A user's favourite in the library. Only its owner sees the list."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="saved_items")
    item = models.ForeignKey(MediaItem, on_delete=models.CASCADE, related_name="saves")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        constraints = [models.UniqueConstraint(fields=["user", "item"], name="save_item_once")]


@receiver(post_save, sender=User)
def create_cultural_profile(sender, instance, created, **kwargs):
    if created:
        CulturalProfile.objects.create(user=instance)


class StoredFile(models.Model):
    """One uploaded file, when files are kept in the database (see culture/storage.py)."""

    name = models.CharField(max_length=255, unique=True)
    content = models.BinaryField()
    size = models.PositiveBigIntegerField()

    def __str__(self):
        return self.name
