from django.core.management.base import BaseCommand

from farm.excel_io import export_workbook


class Command(BaseCommand):
    help = "Export database to chorva-format Excel workbook"

    def add_arguments(self, parser):
        parser.add_argument(
            "-o", "--output",
            default="chorva_export.xlsx",
            help="Output file path",
        )

    def handle(self, *args, **options):
        buffer = export_workbook()
        output = options["output"]
        with open(output, "wb") as f:
            f.write(buffer.getvalue())
        self.stdout.write(self.style.SUCCESS(f"Exported to {output}"))
