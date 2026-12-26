from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError

from security import audit
from security.models import TwoFactor


class Command(BaseCommand):
    help = "Turn off two-step login for a member who lost their phone and recovery codes."

    def add_arguments(self, parser):
        parser.add_argument("username")

    def handle(self, *args, **options):
        user = User.objects.filter(username=options["username"]).first()
        if not user:
            raise CommandError(f"There is no user called {options['username']!r}.")
        TwoFactor.objects.filter(user=user).delete()
        audit.log(None, "two_factor_reset_on_server", user.username)
        if options["verbosity"]:
            self.stdout.write(self.style.SUCCESS(
                f"Two-step login is off for {user.username}."))
