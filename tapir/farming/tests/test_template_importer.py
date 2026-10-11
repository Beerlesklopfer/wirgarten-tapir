from io import StringIO

from django.core.management import call_command

from tapir.farming.models import Crop, PlantFamily
from tapir.farming.services.template_importer import FarmingTemplateImporter
from tapir.wirgarten.tests.test_utils import TapirIntegrationTest, TapirUnitTest


class TestFarmingTemplateImporter(TapirIntegrationTest):
    def test_importTemplates_emptyDatabase_createsFamiliesAndCrops(self):
        data = FarmingTemplateImporter.load_templates()

        result = FarmingTemplateImporter.import_templates()

        self.assertEqual(len(data["families"]), PlantFamily.objects.count())
        self.assertEqual(len(data["crops"]), Crop.objects.count())
        self.assertEqual(len(data["crops"]), result.crops_created)
        carrot = Crop.objects.get(name="Möhre")
        self.assertEqual("Doldenblütler", carrot.family.name)
        self.assertTrue(carrot.is_storable)
        self.assertRegex(carrot.color, r"^#[0-9a-f]{6}$")

    def test_importTemplates_twice_keepsOwnChanges(self):
        FarmingTemplateImporter.import_templates()
        Crop.objects.filter(name="Möhre").update(days_to_harvest=123)

        result = FarmingTemplateImporter.import_templates()

        self.assertEqual(0, result.crops_created)
        self.assertEqual(123, Crop.objects.get(name="Möhre").days_to_harvest)

    def test_importTemplates_update_overwritesWithTemplateValues(self):
        FarmingTemplateImporter.import_templates()
        Crop.objects.filter(name="Möhre").update(days_to_harvest=123)

        FarmingTemplateImporter.import_templates(update=True)

        self.assertEqual(100, Crop.objects.get(name="Möhre").days_to_harvest)

    def test_command_printsSummary(self):
        out = StringIO()

        call_command("farming_import_templates", stdout=out)

        self.assertIn("Kulturen:", out.getvalue())


class TestTemplateData(TapirUnitTest):
    def test_templates_everyCropHasAKnownFamilyAndPlausibleValues(self):
        data = FarmingTemplateImporter.load_templates()
        families = {family["name"] for family in data["families"]}
        names = [crop["name"] for crop in data["crops"]]

        self.assertEqual(len(names), len(set(names)))
        for crop in data["crops"]:
            with self.subTest(crop=crop["name"]):
                self.assertIn(crop["family"], families)
                self.assertGreater(crop["days_to_harvest"], 0)
                self.assertGreater(crop["yield_per_plant"], 0)
                if crop["default_method"] == "direct":
                    self.assertEqual(0, crop["days_in_nursery"])

    def test_shade_staysValidHex(self):
        for index in range(10):
            self.assertRegex(
                FarmingTemplateImporter.shade("#0072B2", index), r"^#[0-9a-f]{6}$"
            )
