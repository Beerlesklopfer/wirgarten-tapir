from django.core.management.base import BaseCommand

from tapir.farming.services.template_importer import FarmingTemplateImporter


class Command(BaseCommand):
    help = "Importiert den Startsatz an Pflanzenfamilien und Kulturen der Anbau-App."

    def add_arguments(self, parser):
        parser.add_argument(
            "--update",
            action="store_true",
            help="Vorhandene Einträge mit den Vorlagewerten überschreiben.",
        )

    def handle(self, *args, **options):
        result = FarmingTemplateImporter.import_templates(update=options["update"])
        self.stdout.write(
            f"Familien: {result.families_created} neu, {result.families_updated} aktualisiert. "
            f"Kulturen: {result.crops_created} neu, {result.crops_updated} aktualisiert, "
            f"{result.crops_skipped} unverändert."
        )
