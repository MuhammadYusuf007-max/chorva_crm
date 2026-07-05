import os

from django.core.management.base import BaseCommand, CommandError

from farm.excel_io import import_workbook


class Command(BaseCommand):
    help = "Import chorva.xlsx workbook into the database"

    def add_arguments(self, parser):
        parser.add_argument(
            "file_path",
            nargs="?",
            default=r"c:\Users\YMukh\Desktop\chorva.xlsx",
            help="Path to chorva.xlsx file",
        )

    def handle(self, *args, **options):
        path = options["file_path"]
        if not os.path.isfile(path):
            raise CommandError(f"File not found: {path}")

        stats = import_workbook(path)
        self.stdout.write(self.style.SUCCESS(
            f"Imported: {stats['workers']} workers, {stats['feed']} feed records, "
            f"{stats['cattle']} cattle, {stats['extra']} extra expenses."
        ))
