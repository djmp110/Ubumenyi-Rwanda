from django.contrib.auth.models import User
from django.core.validators import FileExtensionValidator, URLValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone

from security.uploads import random_name, validate_audio, validate_pdf, validate_video

PICTURE_TYPES = ["jpg", "jpeg", "png", "webp"]


def chapter_file(instance, filename):
    return random_name("chapters", filename)


def phrase_audio_file(instance, filename):
    return random_name("phrases", filename)


AUDIO_TYPES = ["mp3", "ogg", "wav", "m4a"]


class Pillar(models.Model):
    """One of the four learning areas."""

    title = models.CharField(max_length=100)
    title_rw = models.CharField("title in Kinyarwanda", max_length=100, blank=True)
    slug = models.SlugField(max_length=110, unique=True)
    description = models.CharField(max_length=300, blank=True)
    order = models.PositiveIntegerField(default=0)
    picture = models.ImageField(
        upload_to=chapter_file, blank=True,
        validators=[FileExtensionValidator(PICTURE_TYPES)])

    class Meta:
        ordering = ["order", "pk"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("pillar_detail", args=[self.slug])


class Course(models.Model):
    SUBJECTS = [("kinyarwanda", "Kinyarwanda"), ("culture", "Culture"),
                ("ikeshamvugo", "Ikeshamvugo")]

    title = models.CharField(max_length=100)
    slug = models.SlugField(max_length=110, unique=True)
    subject = models.CharField(max_length=12, choices=SUBJECTS, default="kinyarwanda")
    description = models.CharField(max_length=300, blank=True)
    order = models.PositiveIntegerField(default=0)
    pillar = models.ForeignKey(
        Pillar, on_delete=models.SET_NULL, null=True, blank=True, related_name="courses")

    class Meta:
        ordering = ["order", "pk"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        if self.subject == "ikeshamvugo":
            return reverse("ikeshamvugo")
        return reverse("course_detail", args=[self.slug])


class LessonQuerySet(models.QuerySet):
    def published(self):
        return self.filter(status="published")

    def visible_to(self, user):
        """Drafts are seen only by their writer and by people who may publish."""
        if user.is_authenticated:
            if user.has_perm("learn.publish_lesson"):
                return self
            return self.filter(models.Q(status="published") | models.Q(author=user))
        return self.published()


class Lesson(models.Model):
    """A chapter: words, text, a book, audio or video, and a quiz."""

    STATUSES = [("draft", "Draft"), ("submitted", "Waiting for review"),
                ("published", "Published")]

    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="lessons")
    title = models.CharField(max_length=100)
    slug = models.SlugField(max_length=110)
    order = models.PositiveIntegerField(default=0)
    intro = models.TextField(blank=True, help_text="Shown above the words.")
    tip = models.TextField(blank=True, help_text="A grammar or culture note.")
    title_rw = models.CharField("title in Kinyarwanda", max_length=100, blank=True)
    body = models.TextField("text in English", blank=True)
    body_rw = models.TextField("text in Kinyarwanda", blank=True)
    picture = models.ImageField(
        upload_to=chapter_file, blank=True,
        validators=[FileExtensionValidator(PICTURE_TYPES)])
    country = models.ForeignKey(
        "culture.Country", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="chapters")
    book = models.FileField(
        upload_to=chapter_file, blank=True, help_text="A PDF, up to 25 MB.",
        validators=[FileExtensionValidator(["pdf"]), validate_pdf])
    audio = models.FileField(
        upload_to=chapter_file, blank=True, help_text="Up to 20 MB.",
        validators=[FileExtensionValidator(AUDIO_TYPES), validate_audio])
    video = models.FileField(
        upload_to=chapter_file, blank=True, help_text="MP4 or WebM, up to 100 MB.",
        validators=[FileExtensionValidator(["mp4", "webm", "mov", "m4v"]), validate_video])
    sources = models.TextField(blank=True, help_text="Where this information comes from.")
    status = models.CharField(max_length=10, choices=STATUSES, default="draft")
    author = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="chapters")
    reviewed_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    published_at = models.DateTimeField(null=True, blank=True)

    objects = LessonQuerySet.as_manager()

    class Meta:
        ordering = ["order", "pk"]
        constraints = [models.UniqueConstraint(fields=["course", "slug"], name="lesson_slug_per_course")]
        permissions = [("publish_lesson", "Can publish chapters")]
        verbose_name = "chapter"

    def __str__(self):
        return f"{self.course}: {self.title}"

    def get_absolute_url(self):
        return reverse("lesson_detail", args=[self.course.slug, self.slug])


class Phrase(models.Model):
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="phrases")
    kinyarwanda = models.CharField(max_length=150)
    english = models.CharField(max_length=150)
    instead_of = models.CharField(
        "do not say", max_length=150, blank=True,
        help_text="Ikeshamvugo: the everyday word this one replaces (ntibavuga).")
    note = models.CharField(max_length=200, blank=True)
    audio = models.FileField(
        upload_to=phrase_audio_file, blank=True,
        help_text="A recording by a Kinyarwanda speaker.",
        validators=[FileExtensionValidator(AUDIO_TYPES), validate_audio],
    )
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "pk"]

    def __str__(self):
        return f"{self.kinyarwanda} = {self.english}"


class Question(models.Model):
    """A written quiz question. Word questions are made from phrases automatically."""

    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="questions")
    prompt = models.CharField(max_length=250)
    correct_answer = models.CharField(max_length=150)
    wrong_answer_1 = models.CharField(max_length=150)
    wrong_answer_2 = models.CharField(max_length=150, blank=True)
    wrong_answer_3 = models.CharField(max_length=150, blank=True)
    explanation = models.CharField(max_length=300, blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "pk"]

    def __str__(self):
        return self.prompt


class LessonProgress(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="lesson_progress")
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="progress")
    best_correct = models.PositiveIntegerField(default=0)
    total = models.PositiveIntegerField(default=0)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "lesson"], name="one_progress_each")]


class LearnerStats(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="learner_stats")
    points = models.PositiveIntegerField(default=0)
    streak = models.PositiveIntegerField(default=0)
    last_active = models.DateField(null=True, blank=True)

    class Meta:
        verbose_name_plural = "learner stats"

    def current_streak(self, today):
        """The streak is lost once a whole day has been missed."""
        if not self.last_active or (today - self.last_active).days > 1:
            return 0
        return self.streak

    def __str__(self):
        return f"{self.user.username}: {self.points} points"


class Note(models.Model):
    """A learner's private note on a chapter. Only its owner ever sees it."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notes")
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="notes")
    body = models.TextField(max_length=3000)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        constraints = [models.UniqueConstraint(fields=["user", "lesson"], name="one_note_each")]


class Certificate(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="certificates")
    pillar = models.ForeignKey(Pillar, on_delete=models.CASCADE, related_name="certificates")
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=30, unique=True)
    issued_at = models.DateTimeField(auto_now_add=True)
    revoked = models.BooleanField("cancelled", default=False)

    class Meta:
        ordering = ["-issued_at"]
        constraints = [models.UniqueConstraint(fields=["user", "pillar"], name="one_certificate_each")]

    def __str__(self):
        return f"{self.code}: {self.name}, {self.pillar}"


class LiveSession(models.Model):
    """A learning session with a teacher or elder."""

    title = models.CharField(max_length=150)
    description = models.TextField(max_length=2000, blank=True)
    host = models.ForeignKey(User, on_delete=models.CASCADE, related_name="hosted_sessions")
    pillar = models.ForeignKey(Pillar, on_delete=models.SET_NULL, null=True, blank=True)
    starts_at = models.DateTimeField()
    duration_minutes = models.PositiveIntegerField(default=60)
    location = models.CharField(max_length=150, blank=True, help_text="If people meet in person.")
    join_url = models.URLField(
        "joining link", blank=True, validators=[URLValidator(schemes=["https"])],
        help_text="Shown only to members who registered. Must start with https://")
    is_cancelled = models.BooleanField("cancelled", default=False)
    attendees = models.ManyToManyField(User, blank=True, related_name="live_sessions")

    class Meta:
        ordering = ["starts_at"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("live_session_detail", args=[self.pk])

    def has_ended(self):
        return self.starts_at + timezone.timedelta(minutes=self.duration_minutes) < timezone.now()
