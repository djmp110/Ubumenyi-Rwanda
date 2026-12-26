import os
import sqlite3
import tempfile
import zipfile
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.utils import timezone

from security import audit


class Command(BaseCommand):
    help = "Save the database and all uploaded files in one private zip file."

    def add_arguments(self, parser):
        parser.add_argument("--keep", type=int, default=14, help="How many backups to keep.")

    def handle(self, *args, **options):
        if connection.vendor != "sqlite":
            raise CommandError("This command is for SQLite. Use your database's own backup tool.")
        folder = Path(settings.BACKUP_DIR)
        folder.mkdir(parents=True, exist_ok=True)
        os.chmod(folder, 0o700)
        target = folder / f"ubumenyi-{timezone.now():%Y%m%d-%H%M%S-%f}.zip"
        media = Path(settings.MEDIA_ROOT)

        with tempfile.TemporaryDirectory() as scratch:
            copy = Path(scratch) / "db.sqlite3"
            connection.ensure_connection()
            destination = sqlite3.connect(copy)
            try:
                connection.connection.backup(destination)  # safe while the site runs
            finally:
                destination.close()
            # Readable by the owner only, from the moment it is created.
            handle = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(handle, "wb") as raw, \
                    zipfile.ZipFile(raw, "w", zipfile.ZIP_DEFLATED) as archive:
                archive.write(copy, "db.sqlite3")
                for path in media.rglob("*") if media.exists() else []:
                    if path.is_file() and not path.is_symlink():
                        archive.write(path, f"media/{path.relative_to(media)}")

        for old in sorted(folder.glob("ubumenyi-*.zip"))[:-options["keep"] or None]:
            old.unlink()
        audit.log(None, "backup_made", target.name)
        if options["verbosity"]:
            self.stdout.write(self.style.SUCCESS(f"Backup saved: {target}"))
