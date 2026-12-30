"""Make the owner account from settings, for hosts where you cannot type commands."""
import os

from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from security import audit


class Command(BaseCommand):
    help = ("Create the owner account from DJANGO_SUPERUSER_USERNAME, _EMAIL and _PASSWORD. "
            "An account that already exists is never changed.")

    def handle(self, *args, **options):
        name = os.environ.get("DJANGO_SUPERUSER_USERNAME", "").strip()
        email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "").strip()
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "")
        if not (name and password):
            self.stdout.write("No owner settings given, so no owner was made.")
            return
        if User.objects.filter(username__iexact=name).exists():
            self.stdout.write(f"The account {name} already exists and was not changed.")
            return
        try:
            validate_password(password, user=User(username=name, email=email))
        except ValidationError as error:
            raise CommandError("Choose a stronger owner password. " + " ".join(error.messages))
        User.objects.create_superuser(name, email, password)
        audit.log(None, "account_created", f"owner {name}")
        self.stdout.write(self.style.SUCCESS(f"Owner account {name} was created."))
