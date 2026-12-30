from datetime import date, datetime, time, timedelta

from django.conf import settings
from django.contrib.auth.models import User
from django.core.files import File
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from culture.models import Country, CulturalStory, Event, MediaItem, Proverb, Tag
from learn import starter_chapters as chapters
from learn import starter_content as content
from learn import starter_culture as culture
from learn import starter_ikeshamvugo as ikeshamvugo
from learn.models import Course, Lesson, Phrase, Pillar, Question


SAMPLES = settings.BASE_DIR / "culture" / "seed_media"


def attach(thing, field, kind, name):
    """Copy a sample file into an empty field. A file you chose yourself stays."""
    if getattr(thing, field):
        return False
    folder, ending = culture.FOLDERS[kind]
    with open(SAMPLES / folder / f"{name}.{ending}", "rb") as source:
        getattr(thing, field).save(f"{name}.{ending}", File(source), save=False)
    return True


def last_saturday(year, month):
    next_month = date(year + month // 12, month % 12 + 1, 1)
    day = next_month - timedelta(days=1)
    return day - timedelta(days=(day.weekday() - 5) % 7)


def first_friday_of_august(year):
    day = date(year, 8, 1)
    return day + timedelta(days=(4 - day.weekday()) % 7)


def next_date(today, make, step_months):
    """The first date made by make(year, month) that has not passed."""
    year, month = today.year, today.month
    while True:
        day = make(year, month)
        if day > today:
            return day
        month += step_months
        year, month = year + (month - 1) // 12, (month - 1) % 12 + 1


class Command(BaseCommand):
    help = "Add starter lessons, proverbs, countries and events. Safe to run again."

    def add_arguments(self, parser):
        parser.add_argument(
            "--author", help="Also add three sample stories under this existing username.",
        )
        parser.add_argument(
            "--only-if-empty", action="store_true",
            help="Do nothing when there are already courses, so deleted samples stay deleted.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options.get("only_if_empty") and Course.objects.exists():
            call_command("setup_roles", verbosity=0)  # keep the roles up to date
            return
        author = None
        if options.get("author"):
            author = User.objects.filter(username=options["author"]).first()
            if not author:
                raise CommandError(f"There is no user called {options['author']!r}.")

        self.load_countries()
        self.load_proverbs()
        self.load_courses()
        self.load_pillars()
        self.load_neighbours()
        self.load_ikeshamvugo()
        call_command("setup_roles", verbosity=0)
        self.load_events()
        self.load_pictures()
        self.load_library()
        if author:
            self.load_stories(author)
        if options["verbosity"]:
            self.stdout.write(self.style.SUCCESS(
                f"Ready: {Course.objects.count()} courses, {Lesson.objects.count()} lessons, "
                f"{Phrase.objects.count()} words and phrases, {Proverb.objects.count()} proverbs, "
                f"{Country.objects.count()} countries."
            ))

    # get_or_create everywhere: your own edits are never overwritten.

    def load_countries(self):
        for slug, name, region, capital, languages, summary, culture in content.COUNTRIES:
            Country.objects.get_or_create(slug=slug, defaults={
                "name": name, "region": region, "capital": capital,
                "languages": languages, "summary": summary, "culture": culture,
            })

    def load_proverbs(self):
        for text, translation, meaning, language in content.PROVERBS:
            Proverb.objects.get_or_create(text=text, defaults={
                "translation": translation, "meaning": meaning, "language": language,
            })

    def load_courses(self):
        order = 0
        for slug, title, description, lessons in content.KINYARWANDA_COURSES:
            order += 1
            course, _ = Course.objects.get_or_create(slug=slug, defaults={
                "title": title, "description": description,
                "subject": "kinyarwanda", "order": order,
            })
            for number, (lesson_slug, name, phrases, intro, tip) in enumerate(lessons, 1):
                lesson, created = Lesson.objects.get_or_create(
                    course=course, slug=lesson_slug,
                    defaults={"title": name, "order": number, "intro": intro, "tip": tip,
                              "status": "published"},
                )
                if created:
                    Phrase.objects.bulk_create([
                        Phrase(lesson=lesson, kinyarwanda=kinyarwanda, english=english,
                               note=note, order=position)
                        for position, (kinyarwanda, english, note) in enumerate(phrases)
                    ])

        for slug, title, description, lessons in content.CULTURE_COURSES:
            order += 1
            course, _ = Course.objects.get_or_create(slug=slug, defaults={
                "title": title, "description": description,
                "subject": "culture", "order": order,
            })
            for number, (lesson_slug, name, intro, questions) in enumerate(lessons, 1):
                lesson, created = Lesson.objects.get_or_create(
                    course=course, slug=lesson_slug,
                    defaults={"title": name, "order": number, "intro": intro,
                              "status": "published"},
                )
                if created:
                    self.add_questions(lesson, questions)

    def add_questions(self, lesson, questions):
        for position, (prompt, right, wrong) in enumerate(questions):
            wrong = list(wrong) + ["", ""]
            Question.objects.create(
                lesson=lesson, prompt=prompt, correct_answer=right,
                wrong_answer_1=wrong[0], wrong_answer_2=wrong[1],
                wrong_answer_3=wrong[2], order=position,
            )

    def load_pillars(self):
        """The four pillars, and a first set of chapters for each."""
        pillars = {}
        for slug, title, title_rw, description, order in chapters.PILLARS:
            pillars[slug], _ = Pillar.objects.get_or_create(slug=slug, defaults={
                "title": title, "title_rw": title_rw, "description": description, "order": order,
            })

        existing = dict(chapters.COURSE_PILLARS)
        for slug, *_ in content.KINYARWANDA_COURSES:
            existing[slug] = "language"
        for slug, pillar in existing.items():
            Course.objects.filter(slug=slug, pillar__isnull=True).update(pillar=pillars[pillar])

        order = len(content.KINYARWANDA_COURSES) + len(content.CULTURE_COURSES)
        for slug, title, description, subject, pillar, lessons in chapters.COURSES:
            order += 1
            course, _ = Course.objects.get_or_create(slug=slug, defaults={
                "title": title, "description": description, "subject": subject,
                "order": order, "pillar": pillars[pillar],
            })
            for number, (lesson_slug, name, name_rw, intro, body, sources, questions) in \
                    enumerate(lessons, 1):
                lesson, created = Lesson.objects.get_or_create(
                    course=course, slug=lesson_slug,
                    defaults={"title": name, "title_rw": name_rw, "order": number,
                              "intro": intro, "body": body, "sources": sources,
                              "status": "published"},
                )
                if created:
                    self.add_questions(lesson, questions)

    def load_neighbours(self):
        """A course about the countries around Rwanda. It belongs to no pillar."""
        slug, title, description = culture.NEIGHBOURS_COURSE
        course, _ = Course.objects.get_or_create(slug=slug, defaults={
            "title": title, "description": description, "subject": "culture",
            "order": Course.objects.count() + 1,
        })
        for number, (country, name, intro, body, sources, questions) in \
                enumerate(culture.NEIGHBOURS, 1):
            lesson, created = Lesson.objects.get_or_create(course=course, slug=country, defaults={
                "title": name, "order": number, "intro": intro, "body": body,
                "sources": sources, "status": "published",
                "country": Country.objects.filter(slug=country).first(),
            })
            if created:
                self.add_questions(lesson, questions)

    def load_ikeshamvugo(self):
        """The special words, one chapter for each topic."""
        slug, title, description = ikeshamvugo.COURSE
        course, _ = Course.objects.get_or_create(slug=slug, defaults={
            "title": title, "description": description, "subject": "ikeshamvugo",
            "order": Course.objects.count() + 1,
            "pillar": Pillar.objects.filter(slug="language").first(),
        })
        for number, (lesson_slug, name, name_rw, intro, sources, words) in \
                enumerate(ikeshamvugo.TOPICS, 1):
            lesson, created = Lesson.objects.get_or_create(
                course=course, slug=lesson_slug,
                defaults={"title": name, "title_rw": name_rw, "order": number, "intro": intro,
                          "sources": "\n".join(sources), "status": "published"},
            )
            if created:
                Phrase.objects.bulk_create([
                    Phrase(lesson=lesson, kinyarwanda=say, english=meaning,
                           instead_of=instead_of, note=note, order=position)
                    for position, (say, meaning, instead_of, note) in enumerate(words)
                ])

    def load_pictures(self):
        """Pictures, videos, sounds and books for pillars, chapters, countries and events."""
        for slug, name in culture.PILLAR_PICTURES.items():
            for pillar in Pillar.objects.filter(slug=slug):
                if attach(pillar, "picture", "picture", name):
                    pillar.save(update_fields=["picture"])
        rwanda = Country.objects.filter(slug="rwanda").first()
        for (course, slug), files in culture.CHAPTER_FILES.items():
            for lesson in Lesson.objects.filter(course__slug=course, slug=slug):
                added = [kind for kind, name in files.items() if attach(lesson, kind, kind, name)]
                about_rwanda = course.endswith("of-rwanda") and course != "neighbours-of-rwanda"
                if about_rwanda and not lesson.country:
                    lesson.country = rwanda
                    added.append("country")
                if added:
                    lesson.save(update_fields=added)
        for slug, name in culture.COUNTRY_PICTURES.items():
            for country in Country.objects.filter(slug=slug):
                if attach(country, "picture", "picture", name):
                    country.save(update_fields=["picture"])
        for start, name in culture.EVENT_PICTURES.items():
            for event in Event.objects.filter(title__startswith=start, created_by=None):
                if attach(event, "picture", "picture", name):
                    event.save(update_fields=["picture"])

    def load_library(self):
        countries = {c.slug: c for c in Country.objects.all()}
        pillars = {p.slug: p for p in Pillar.objects.all()}
        for kind, name, cover, title, country, pillar, description in culture.LIBRARY:
            if MediaItem.objects.filter(title=title).exists():
                continue
            item = MediaItem(
                kind=kind, title=title, description=description, country=countries.get(country),
                pillar=pillars.get(pillar), credit=culture.CREDITS[kind], status="published",
                published_at=timezone.now())
            attach(item, "file", kind, name)
            if cover:
                attach(item, "cover", "picture", cover)
            item.save()

    def load_events(self):
        today = timezone.localdate()
        rwanda = Country.objects.filter(slug="rwanda").first()
        events = [
            ("Umuganda: community work day", next_date(today, last_saturday, 1), time(8, 0),
             "Across Rwanda", rwanda,
             "On the last Saturday of the month, neighbours work together for their community."),
            ("Umuganura: national harvest day",
             next_date(today, lambda year, month: first_friday_of_august(year), 12), time(10, 0),
             "Across Rwanda", rwanda, "Giving thanks for the harvest and sharing it."),
            ("Kwibuka: remembering the genocide against the Tutsi",
             next_date(today, lambda year, month: date(year, 4, 7), 12), time(9, 0),
             "Across Rwanda and around the world", rwanda,
             "The national week of mourning begins. Rwandans remember the people who were killed "
             "and support survivors."),
            ("International Mother Language Day",
             next_date(today, lambda year, month: date(year, 2, 21), 12), time(10, 0),
             "Worldwide", None,
             "A day to celebrate the languages we grew up with. Teach someone a word of yours."),
        ]
        for title, day, clock, location, country, description in events:
            starts_at = timezone.make_aware(datetime.combine(day, clock))
            event, created = Event.objects.get_or_create(title=title, defaults={
                "starts_at": starts_at, "location": location,
                "country": country, "description": description,
            })
            if not created and event.starts_at < timezone.now():
                event.starts_at = starts_at  # move a yearly or monthly day forward
                event.save(update_fields=["starts_at"])

    def load_stories(self, author):
        for title, category, slug, tags, text in content.SAMPLE_STORIES:
            story, created = CulturalStory.objects.get_or_create(
                user=author, title=title,
                defaults={"category": category, "content": text,
                          "country": Country.objects.filter(slug=slug).first()},
            )
            if created:
                for name in tags:
                    tag, _ = Tag.objects.get_or_create(slug=slugify(name), defaults={"name": name})
                    story.tags.add(tag)
