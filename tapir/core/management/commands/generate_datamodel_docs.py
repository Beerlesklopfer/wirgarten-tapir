from pathlib import Path

from django.core.management.base import BaseCommand

from tapir.core.services.data_model_docs_descriptions import APP_DESCRIPTIONS
from tapir.core.services.data_model_docs_generator import DataModelDocsGenerator


class Command(BaseCommand):
    help = "Writes the data model pages of the developer wiki (Markdown + Mermaid)."

    def add_arguments(self, parser):
        parser.add_argument("--output", default="docs/wiki")

    def handle(self, *args, **options):
        written = DataModelDocsGenerator.generate(
            Path(options["output"]), APP_DESCRIPTIONS
        )
        for path in written:
            self.stdout.write(str(path))
