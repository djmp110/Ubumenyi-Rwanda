"""Example accounts and activity, so that every part of both portals can be tried.

For your own computer only. It refuses to run when DEBUG is off, and it never stores a
password in the code: new ones are made and shown each time.
"""
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from community.models import (
    Bookmark, Comment, Follow, ForumReply, ForumTopic, Like, Message, Notification, Report,
)
from culture.models import Country, CulturalStory, Event, MediaItem, SavedItem, Tag
from learn.certificates import new_code
from learn.management.commands.seed_content import attach
from learn.models import Certificate, Course, Lesson, LiveSession, Note, Pillar, Question
from learn.quiz import record_result
from portal.models import Membership, Suggestion

# name, staff group, role
ACCOUNTS = [("demo_learner", None, "student"), ("demo_friend", None, "student"),
            ("demo_teacher", "Teacher", "teacher"), ("demo_admin", "Content admin", "admin"),
            ("demo_agent", None, "agent"), ("demo_shareholder", None, "shareholder")]

EXAMPLE = "\n\n(An example made for trying the site.)"


def email_of(name):
    return f"{name}@demo.invalid"  # .invalid can never be a real address


class Command(BaseCommand):
    help = "Make demo accounts with example activity (development only). --remove deletes them."

    def add_arguments(self, parser):
        parser.add_argument(
            "--remove", action="store_true",
            help="Delete the demo accounts and everything they made.")

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Demo accounts are for your own computer, not for a live site.")
        for name, *_ in ACCOUNTS:
            account = User.objects.filter(username=name).first()
            if account and account.email != email_of(name):
                raise CommandError(
                    f"An account called {name} already exists and is not a demo account. "
                    "Nothing was changed.")
        if options["remove"]:
            self.remove()
        else:
            self.create()

    @transaction.atomic
    def remove(self):
        users = User.objects.filter(username__in=[name for name, *_ in ACCOUNTS])
        Lesson.objects.filter(author__in=users).delete()
        MediaItem.objects.filter(author__in=users).delete()
        Event.objects.filter(created_by__in=users).delete()
        users.delete()
        self.stdout.write("The demo accounts and their examples are gone.")

    @transaction.atomic
    def create(self):
        call_command("seed_content", verbosity=0)
        users, secrets_shown = {}, []
        for name, group, role in ACCOUNTS:
            user, _ = User.objects.get_or_create(username=name, defaults={"email": email_of(name)})
            password = secrets.token_urlsafe(12)
            user.set_password(password)
            user.is_staff = bool(group)
            user.is_active = True
            user.save()
            user.groups.set([Group.objects.get(name=group)] if group else [])
            Membership.objects.update_or_create(user=user, defaults={"role": role, "wanted": ""})
            users[name] = user
            secrets_shown.append((name, password, role.capitalize()))

        self.learner(users["demo_learner"], users["demo_friend"], users["demo_teacher"])
        self.teacher(users["demo_teacher"])
        self.agent(users["demo_agent"], users["demo_friend"])
        Suggestion.objects.get_or_create(
            user=users["demo_shareholder"],
            text="Add more children's books in Kinyarwanda." + EXAMPLE)

        self.stdout.write("Demo accounts (the passwords are shown only now):\n")
        for name, password, role in secrets_shown:
            self.stdout.write(f"  {name:14} {password}   {role}")
        self.stdout.write(
            "\nUsers sign in at /login/ and land in their portal at /my/."
            "\nTeachers and administrators sign in at /manage/login/. The first time, they set up "
            "two-step login with an authenticator app."
            "\nRemove all of this with: python manage.py seed_demo --remove")

    def story(self, user, title, text, category, tag, **media):
        story, created = CulturalStory.objects.get_or_create(
            user=user, title=title,
            defaults={"content": text + EXAMPLE, "category": category,
                      "country": Country.objects.filter(slug="rwanda").first()})
        if created:
            for kind, name in media.items():
                attach(story, "image" if kind == "picture" else kind, kind, name)
            story.save()
            story.tags.add(Tag.objects.get_or_create(slug=tag, defaults={"name": tag})[0])
        return story

    def learner(self, learner, friend, teacher):
        harvest = self.story(
            learner, "How my family shares at Umuganura",
            "In August we cook together and the oldest person thanks everyone for the work of "
            "the year. Children bring water and sorghum.", "tradition", "harvest",
            picture="umuganura")
        self.story(
            learner, "Our drum group practises on Saturday",
            "We start slowly and listen to the biggest drum. Watch the short video.",
            "song", "drums", video="ingoma-drums")
        basket = self.story(
            friend, "My aunt teaches me to weave",
            "A small basket took me three weeks. She says patience is part of the pattern.",
            "craft", "weaving", picture="agaseke")

        Follow.objects.get_or_create(follower=friend, following=learner)
        Follow.objects.get_or_create(follower=learner, following=friend)
        Like.objects.get_or_create(user=friend, story=harvest)
        Comment.objects.get_or_create(
            story=harvest, user=friend, body="We do this too. My grandmother sings while cooking.")
        spam, _ = Comment.objects.get_or_create(
            story=harvest, user=friend, body="CHEAP WATCHES!!! Visit my shop today!!!")
        Report.objects.get_or_create(
            reporter=learner, comment=spam,
            defaults={"reason": "spam", "details": "This is advertising."})
        Bookmark.objects.get_or_create(user=learner, story=basket)
        for verb, story in (("follow", None), ("like", harvest), ("comment", harvest)):
            Notification.objects.get_or_create(
                recipient=learner, actor=friend, verb=verb, story=story)
        Message.objects.get_or_create(
            sender=friend, recipient=learner,
            body="Muraho! Did you watch the drum video in the library?")

        arts = Pillar.objects.get(slug="arts-and-music")
        topic, _ = ForumTopic.objects.get_or_create(
            author=learner, title="Which Rwandan dance would you like to learn?",
            defaults={"pillar": arts, "body": "I want to learn the steps of the Intore." + EXAMPLE})
        ForumReply.objects.get_or_create(
            topic=topic, author=teacher,
            body="Start by listening to the drum and marking the beat with your feet.")
        ForumReply.objects.get_or_create(
            topic=topic, author=friend, body="I would like to learn the dance with the baskets.")

        session = LiveSession.objects.filter(
            host=teacher, title="Three first Intore steps").first()
        if not session:
            session = LiveSession.objects.create(
                host=teacher, title="Three first Intore steps", pillar=arts,
                description="Wear comfortable clothes. We practise slowly." + EXAMPLE,
                starts_at=timezone.now() + timedelta(days=7), location="Example hall, Kigali")
        session.attendees.add(learner)

        event, created = Event.objects.get_or_create(
            title="Saturday dance practice", created_by=learner,
            defaults={"location": "Example school yard, Huye",
                      "country": Country.objects.filter(slug="rwanda").first(),
                      "description": "Everyone is welcome to watch or join." + EXAMPLE,
                      "starts_at": timezone.now() + timedelta(days=10)})
        if created and attach(event, "picture", "picture", "intore"):
            event.save(update_fields=["picture"])

        drums = Lesson.objects.get(course__slug="arts-of-rwanda", slug="drums")
        Note.objects.get_or_create(user=learner, lesson=drums, defaults={
            "body": "Ingoma means drum, and also a king's reign. Ask grandfather about it."})
        for title in ("Intore dance (animation)", "Imigongo: the raised patterns of Rwanda"):
            item = MediaItem.objects.filter(title=title).first()
            if item:
                SavedItem.objects.get_or_create(user=learner, item=item)

        # One whole pillar passed, so there is a certificate to look at.
        heritage = Pillar.objects.get(slug="heritage-and-environment")
        for lesson in Lesson.objects.published().filter(course__pillar=heritage):
            total = max(1, lesson.questions.count())
            record_result(learner, lesson, total, total)
        Certificate.objects.get_or_create(
            user=learner, pillar=heritage,
            defaults={"name": "Demo Learner", "code": new_code()})

    def agent(self, agent, friend):
        """An invite that worked, and a story, an event and a picture waiting for an admin."""
        rwanda = Country.objects.filter(slug="rwanda").first()
        agent.membership.invite()
        Membership.objects.filter(user=friend).update(invited_by=agent)
        CulturalStory.objects.get_or_create(
            user=agent, title="Example from an agent: market day", defaults={
                "content": "On market day people come early to greet, sell and buy." + EXAMPLE,
                "category": "tradition", "country": rwanda,
                "is_hidden": True, "is_waiting": True})
        Event.objects.get_or_create(
            title="Example from an agent: story evening", created_by=agent, defaults={
                "location": "Example library, Musanze", "country": rwanda,
                "description": "Elders tell stories and children ask questions." + EXAMPLE,
                "starts_at": timezone.now() + timedelta(days=14), "is_waiting": True})
        if not MediaItem.objects.filter(author=agent).exists():
            item = MediaItem(
                kind="picture", title="Example from an agent: a woven mat", author=agent,
                status="submitted", credit="Drawing made for Ubumenyi (not a photograph).",
                country=rwanda, description="Sent by the demo agent." + EXAMPLE)
            attach(item, "file", "picture", "agaseke")
            item.save()

    def teacher(self, teacher):
        """Work at each step: a draft, a chapter and a picture waiting for review."""
        course = Course.objects.get(slug="arts-of-rwanda")
        for slug, title, status, body in (
                ("example-ikembe", "Example draft: the ikembe", "draft",
                 "The ikembe is a small instrument with metal tongues, played with the thumbs."),
                ("example-greetings", "Example: greeting an elder", "submitted",
                 "Greet older people first and give them time to answer. Listen before you speak.")):
            lesson, created = Lesson.objects.get_or_create(course=course, slug=slug, defaults={
                "title": title, "status": status, "author": teacher, "body": body + EXAMPLE,
                "intro": "Written by the demo teacher.", "order": 20})
            if created:
                Question.objects.create(
                    lesson=lesson, prompt="Who is this example written by?",
                    correct_answer="The demo teacher", wrong_answer_1="A visitor")

        if not MediaItem.objects.filter(author=teacher).exists():
            item = MediaItem(
                kind="picture", title="Example upload: a woven basket", author=teacher,
                status="submitted", credit="Drawing made for Ubumenyi (not a photograph).",
                country=Country.objects.filter(slug="rwanda").first(),
                description="Waiting for a content administrator to publish it." + EXAMPLE)
            attach(item, "file", "picture", "agaseke")
            item.save()
