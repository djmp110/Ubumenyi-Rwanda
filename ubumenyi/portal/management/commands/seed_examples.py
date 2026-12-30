"""Put an example in every part of the site: stories, discussions, live sessions, comments.

It works once. What you delete afterwards stays deleted, also after the next deploy.
"""
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from community.models import Comment, ForumReply, ForumTopic, ItemComment
from culture.models import Country, CulturalProfile, CulturalStory, MediaItem, Tag
from learn import starter_content
from learn.management.commands.seed_content import attach
from learn.models import Lesson, LiveSession, Pillar
from portal import sample_content as sample
from portal.models import Suggestion
from security.models import AuditEvent

DONE = "examples_added"


class Command(BaseCommand):
    help = "Put a marked example in every part of the site. Works once. Run seed_content first."

    @transaction.atomic
    def handle(self, *args, **options):
        if AuditEvent.objects.filter(action=DONE).exists():
            return self.say(options, "The examples were added before. Nothing changed.")
        if not Pillar.objects.exists():
            return self.say(options, "Run seed_content first. Nothing changed.")
        if User.objects.filter(username__iexact=sample.ACCOUNT).exists():
            return self.say(
                options, f"An account called {sample.ACCOUNT} already exists. Nothing changed.")

        owner = User(username=sample.ACCOUNT)
        owner.set_unusable_password()
        owner.save()
        CulturalProfile.objects.update_or_create(user=owner, defaults={"bio": sample.ACCOUNT_BIO})

        pillars = {pillar.slug: pillar for pillar in Pillar.objects.all()}
        self.stories(owner)
        self.discussions(owner, pillars)
        self.sessions(owner, pillars)
        self.comments(owner)
        Suggestion.objects.create(user=owner, text=sample.SUGGESTION)
        AuditEvent.objects.create(action=DONE)
        self.say(options, "The examples are on the site.")

    def say(self, options, text):
        if options["verbosity"]:
            self.stdout.write(text)

    def stories(self, owner):
        stories = [sample.VIDEO_STORY, *starter_content.SAMPLE_STORIES]
        for (title, category, country, tags, text), (field, kind, name) in zip(
                stories, sample.STORY_FILES):
            story = CulturalStory.objects.create(
                user=owner, title=f"Example: {title}", category=category,
                content=text + sample.NOTE,
                country=Country.objects.filter(slug=country).first())
            attach(story, field, kind, name)
            story.save()
            for word in tags:
                story.tags.add(Tag.objects.get_or_create(slug=word, defaults={"name": word})[0])

    def discussions(self, owner, pillars):
        for slug, title, body, reply in sample.DISCUSSIONS:
            topic = ForumTopic.objects.create(
                author=owner, pillar=pillars.get(slug), title=f"Example: {title}",
                body=body + sample.NOTE)
            ForumReply.objects.create(topic=topic, author=owner, body=f"Example reply: {reply}")

    def sessions(self, owner, pillars):
        ten_today = timezone.localtime().replace(hour=10, minute=0, second=0, microsecond=0)
        for title, slug, days, minutes, description in sample.SESSIONS:
            LiveSession.objects.create(
                host=owner, title=f"Example: {title}", pillar=pillars.get(slug),
                description=description + sample.NOTE, location=sample.SESSION_PLACE,
                starts_at=ten_today + timedelta(days=days), duration_minutes=minutes)

    def comments(self, owner):
        story = CulturalStory.objects.filter(user=owner).order_by("-pk").first()
        if story:
            Comment.objects.create(story=story, user=owner, body=sample.STORY_COMMENT)
        item = MediaItem.objects.published().order_by("pk").first()
        if item:
            ItemComment.objects.create(media=item, user=owner, body=sample.MEDIA_COMMENT)
        chapter = Lesson.objects.published().filter(
            course__subject="kinyarwanda").order_by("course__order", "order").first()
        if chapter:
            ItemComment.objects.create(lesson=chapter, user=owner, body=sample.CHAPTER_COMMENT)
