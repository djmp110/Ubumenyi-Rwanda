from django.apps import apps
from django.contrib.auth.management import create_permissions
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

ALL = ("add", "change", "delete", "view")

ROLES = {
    "Teacher": {
        "learn.lesson": ("add", "change", "view"),
        "learn.phrase": ALL,
        "learn.question": ALL,
        "learn.livesession": ("add", "change", "view"),
        "culture.mediaitem": ("add", "change", "view"),
        "culture.event": ("add", "change", "view"),
        "culture.country": ("add", "change", "view"),
        "culture.proverb": ("add", "change", "view"),
    },
    "Content admin": {
        "learn.pillar": ALL,
        "learn.course": ALL,
        "learn.lesson": ALL + ("publish",),
        "learn.phrase": ALL,
        "learn.question": ALL,
        "learn.livesession": ALL,
        "culture.proverb": ALL,
        "culture.country": ALL,
        "culture.event": ALL,
        "culture.tag": ALL,
        "culture.mediaitem": ALL + ("publish",),
        "culture.culturalstory": ("change", "view"),
        "community.report": ("change", "view"),
        "community.comment": ("change", "view"),
        "community.forumtopic": ("change", "view"),
        "community.forumreply": ("change", "view"),
        "security.auditevent": ("view",),
    },
}


class Command(BaseCommand):
    help = "Create the Teacher and Content admin roles. Safe to run again."

    def handle(self, *args, **options):
        for config in apps.get_app_configs():
            create_permissions(config, verbosity=0)
        for role, models in ROLES.items():
            group, _ = Group.objects.get_or_create(name=role)
            wanted = []
            for label, actions in models.items():
                app_label, model = label.split(".")
                codes = [f"{action}_{model}" for action in actions]
                wanted += Permission.objects.filter(
                    content_type__app_label=app_label, codename__in=codes)
            group.permissions.set(wanted)
        if options["verbosity"]:
            self.stdout.write(self.style.SUCCESS("Roles ready: Teacher, Content admin."))
