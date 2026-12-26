from django.contrib.auth.models import User
from django.db import models
from django.urls import reverse
from django.utils import timezone

from culture.models import CulturalStory


class Comment(models.Model):
    story = models.ForeignKey(CulturalStory, on_delete=models.CASCADE, related_name="comments")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="comments")
    parent = models.ForeignKey(
        "self", on_delete=models.CASCADE, null=True, blank=True, related_name="replies",
    )
    body = models.TextField(max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)
    is_hidden = models.BooleanField(default=False)

    class Meta:
        ordering = ["created_at", "pk"]

    def __str__(self):
        return f"{self.user.username}: {self.body[:40]}"


class Like(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="likes")
    story = models.ForeignKey(CulturalStory, on_delete=models.CASCADE, related_name="likes")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "story"], name="one_like_each")]


class Bookmark(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="bookmarks")
    story = models.ForeignKey(CulturalStory, on_delete=models.CASCADE, related_name="bookmarks")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["user", "story"], name="one_bookmark_each")]


class Follow(models.Model):
    follower = models.ForeignKey(User, on_delete=models.CASCADE, related_name="following_set")
    following = models.ForeignKey(User, on_delete=models.CASCADE, related_name="follower_set")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["follower", "following"], name="follow_once"),
            models.CheckConstraint(
                condition=~models.Q(follower=models.F("following")), name="no_self_follow",
            ),
        ]


class Notification(models.Model):
    VERBS = [
        ("follow", "started following you"),
        ("like", "liked your story"),
        ("comment", "commented on your story"),
        ("reply", "replied to your comment"),
        ("answer", "replied to your discussion"),
    ]

    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    actor = models.ForeignKey(User, on_delete=models.CASCADE, related_name="+")
    verb = models.CharField(max_length=10, choices=VERBS)
    story = models.ForeignKey(CulturalStory, on_delete=models.CASCADE, null=True, blank=True)
    topic = models.ForeignKey(
        "ForumTopic", on_delete=models.CASCADE, null=True, blank=True, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at", "-pk"]


class Message(models.Model):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sent_messages")
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name="received_messages")
    body = models.TextField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)
    is_hidden = models.BooleanField(default=False, help_text="Hidden by a moderator.")

    class Meta:
        ordering = ["created_at", "pk"]


class Report(models.Model):
    REASONS = [
        ("spam", "Spam or advertising"),
        ("abuse", "Insults or harassment"),
        ("false", "False information about a culture"),
        ("copyright", "Copied without permission"),
        ("other", "Something else"),
    ]

    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name="reports")
    story = models.ForeignKey(
        CulturalStory, on_delete=models.CASCADE, null=True, blank=True, related_name="reports",
    )
    comment = models.ForeignKey(
        Comment, on_delete=models.CASCADE, null=True, blank=True, related_name="reports",
    )
    topic = models.ForeignKey(
        "ForumTopic", on_delete=models.CASCADE, null=True, blank=True, related_name="reports")
    reply = models.ForeignKey(
        "ForumReply", on_delete=models.CASCADE, null=True, blank=True, related_name="reports")
    message = models.ForeignKey(
        Message, on_delete=models.CASCADE, null=True, blank=True, related_name="reports")
    reason = models.CharField(max_length=12, choices=REASONS)
    details = models.TextField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved = models.BooleanField(default=False)

    class Meta:
        ordering = ["resolved", "-created_at"]

    def __str__(self):
        if self.message:  # private: do not copy its text into lists
            target = f"a message from {self.message.sender.username}"
        else:
            target = self.story or self.comment or self.topic or self.reply
        return f"{self.get_reason_display()}: {target}"


class ForumTopic(models.Model):
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name="forum_topics")
    pillar = models.ForeignKey(
        "learn.Pillar", on_delete=models.SET_NULL, null=True, blank=True, related_name="topics")
    title = models.CharField(max_length=150)
    body = models.TextField(max_length=3000)
    created_at = models.DateTimeField(auto_now_add=True)
    last_activity = models.DateTimeField(default=timezone.now)
    is_hidden = models.BooleanField(default=False, help_text="Hidden by a moderator.")
    is_locked = models.BooleanField(default=False, help_text="No more replies.")

    class Meta:
        ordering = ["-last_activity", "-pk"]
        verbose_name = "discussion"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("forum_topic", args=[self.pk])


class ForumReply(models.Model):
    topic = models.ForeignKey(ForumTopic, on_delete=models.CASCADE, related_name="replies")
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name="forum_replies")
    body = models.TextField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)
    is_hidden = models.BooleanField(default=False)

    class Meta:
        ordering = ["created_at", "pk"]
        verbose_name_plural = "forum replies"

    def __str__(self):
        return f"{self.author.username}: {self.body[:40]}"


class Block(models.Model):
    """One member refusing contact from another."""

    blocker = models.ForeignKey(User, on_delete=models.CASCADE, related_name="blocks_made")
    blocked = models.ForeignKey(User, on_delete=models.CASCADE, related_name="blocked_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["blocker", "blocked"], name="block_once"),
            models.CheckConstraint(
                condition=~models.Q(blocker=models.F("blocked")), name="no_self_block"),
        ]
