import tempfile
from pathlib import Path

from django.test import SimpleTestCase

from tapir.core.services.data_model_docs_descriptions import APP_DESCRIPTIONS
from tapir.core.services.data_model_docs_generator import DataModelDocsGenerator


class TestDataModelDocsGenerator(SimpleTestCase):
    def test_generate_writesOverviewAndOnePagePerApp(self):
        with tempfile.TemporaryDirectory() as directory:
            written = DataModelDocsGenerator.generate(Path(directory), APP_DESCRIPTIONS)

            names = {path.name for path in written}
            farming_page = (
                Path(directory) / "Development-Datenmodell-Anbau.md"
            ).read_text(encoding="utf-8")

        self.assertIn("Development-Datenmodell.md", names)
        self.assertIn("Development-Datenmodell-Baeckerei.md", names)
        self.assertIn("```mermaid\nerDiagram", farming_page)
        self.assertIn("PlantFamily ||--o{ Crop", farming_page)
        self.assertIn("wirgarten_Product ||--o{ ShareContent", farming_page)
        self.assertIn("### ShareContent", farming_page)

    def test_generate_logEntriesAreListedSeparately(self):
        with tempfile.TemporaryDirectory() as directory:
            DataModelDocsGenerator.generate(Path(directory), APP_DESCRIPTIONS)
            deliveries_page = (
                Path(directory) / "Development-Datenmodell-Lieferungen.md"
            ).read_text(encoding="utf-8")

        before, after = deliveries_page.split("## Protokolleinträge")
        self.assertIn("### JokerUsedLogEntry", after)
        self.assertNotIn("JokerUsedLogEntry {", before)
