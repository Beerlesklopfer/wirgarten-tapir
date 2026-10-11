import datetime
from decimal import Decimal

from django.urls import reverse

from tapir.farming.models import Crop, PlantFamily, ShareContent
from tapir.farming.tests.factories import CropFactory, enable_farming
from tapir.farming.tests.test_navigation import grant_only
from tapir.farming.views_templates import STUB_PAGES
from tapir.wirgarten.constants import Permission
from tapir.wirgarten.parameters import ParameterDefinitions
from tapir.wirgarten.tests.factories import MemberFactory, ProductFactory
from tapir.wirgarten.tests.test_utils import TapirIntegrationTest


class FarmingApiTestCase(TapirIntegrationTest):
    @classmethod
    def setUpTestData(cls):
        ParameterDefinitions().import_definitions(bulk_create=True)

    def setUp(self):
        super().setUp()
        enable_farming()

    def login_member(self):
        self.client.force_login(MemberFactory.create(is_superuser=False))


class TestCropApi(FarmingApiTestCase):
    def test_list_farmingDisabled_returns403(self):
        self._set_parameter("wirgarten.farming.enabled", False)
        self._login_as_admin()

        response = self.client.get(reverse("farming:crops-list"))

        self.assertStatusCode(response, 403)

    def test_list_withoutRole_returns403(self):
        self.login_member()

        response = self.client.get(reverse("farming:crops-list"))

        self.assertStatusCode(response, 403)

    def test_list_viewRole_returnsCrops(self):
        CropFactory.create(name="Möhre")
        self.login_member()

        with grant_only(Permission.Farming.VIEW):
            response = self.client.get(reverse("farming:crops-list"))

        self.assertStatusCode(response, 200)
        self.assertEqual(["Möhre"], [crop["name"] for crop in response.json()])

    def test_create_viewRoleOnly_returns403(self):
        family = PlantFamily.objects.create(name="Doldenblütler")
        self.login_member()

        with grant_only(Permission.Farming.VIEW):
            response = self.client.post(
                reverse("farming:crops-list"),
                self.crop_payload(family),
                content_type="application/json",
            )

        self.assertStatusCode(response, 403)
        self.assertFalse(Crop.objects.exists())

    def test_create_manageRole_createsCrop(self):
        family = PlantFamily.objects.create(name="Doldenblütler")
        self.login_member()

        with grant_only(Permission.Farming.VIEW, Permission.Farming.MANAGE):
            response = self.client.post(
                reverse("farming:crops-list"),
                self.crop_payload(family),
                content_type="application/json",
            )

        self.assertStatusCode(response, 201)
        self.assertEqual("Doldenblütler", response.json()["family_name"])

    def test_deleteFamily_stillUsedByCrop_returns409(self):
        crop = CropFactory.create()
        self._login_as_admin()

        response = self.client.delete(
            reverse("farming:plant-families-detail", args=[crop.family_id])
        )

        self.assertStatusCode(response, 409)

    @staticmethod
    def crop_payload(family):
        return {
            "name": "Möhre",
            "family": family.id,
            "days_to_harvest": 100,
            "row_spacing_cm": 30,
            "plant_spacing_cm": 3,
            "yield_per_plant": "0.08",
        }


class TestShareContentApi(FarmingApiTestCase):
    def test_create_endBeforeStart_returns400(self):
        self._login_as_admin()

        response = self.client.post(
            reverse("farming:share-contents-list"),
            {
                "product": ProductFactory.create().id,
                "crop": CropFactory.create().id,
                "valid_from": "2026-06-01",
                "valid_to": "2026-05-01",
                "quantity_per_share": "1",
            },
            content_type="application/json",
        )

        self.assertStatusCode(response, 400)
        self.assertFalse(ShareContent.objects.exists())


class TestDemandApi(FarmingApiTestCase):
    def test_demand_missingDates_returns400(self):
        self._login_as_admin()

        response = self.client.get(reverse("farming:api-demand"))

        self.assertStatusCode(response, 400)

    def test_demand_rangeTooLong_returns400(self):
        self._login_as_admin()

        response = self.client.get(
            reverse("farming:api-demand"),
            {"start_date": "2026-01-01", "end_date": "2027-12-31"},
        )

        self.assertStatusCode(response, 400)

    def test_demand_unknownPlanningBasis_returns400(self):
        self._login_as_admin()

        response = self.client.get(
            reverse("farming:api-demand"),
            {
                "start_date": "2026-03-09",
                "end_date": "2026-03-15",
                "planning_basis": "guess",
            },
        )

        self.assertStatusCode(response, 400)

    def test_demand_noShareContents_returnsEmptyList(self):
        self._login_as_admin()

        response = self.client.get(
            reverse("farming:api-demand"),
            {"start_date": "2026-03-09", "end_date": "2026-03-15"},
        )

        self.assertStatusCode(response, 200)
        self.assertEqual([], response.json())

    def test_demandCsv_returnsCsvWithHeader(self):
        self._login_as_admin()

        response = self.client.get(
            reverse("farming:api-demand-csv"),
            {"start_date": "2026-03-09", "end_date": "2026-03-15"},
        )

        self.assertStatusCode(response, 200)
        self.assertTrue(response["Content-Type"].startswith("text/csv"))
        self.assertIn("Jahr;KW;Liefertag", response.content.decode("utf-8-sig"))


class TestImportTemplatesApi(FarmingApiTestCase):
    def test_import_viewRoleOnly_returns403(self):
        self.login_member()

        with grant_only(Permission.Farming.VIEW):
            response = self.client.post(reverse("farming:api-import-templates"))

        self.assertStatusCode(response, 403)

    def test_import_manageRole_createsCrops(self):
        self._login_as_admin()

        response = self.client.post(reverse("farming:api-import-templates"))

        self.assertStatusCode(response, 200)
        self.assertGreater(response.json()["crops_created"], 40)
        self.assertTrue(Crop.objects.filter(name="Möhre").exists())


class TestFarmingPages(FarmingApiTestCase):
    def test_masterDataAndDemandPages_render(self):
        self._login_as_admin()

        for url_name in ["farming:master-data", "farming:demand"]:
            with self.subTest(url_name=url_name):
                response = self.client.get(reverse(url_name))
                self.assertStatusCode(response, 200)
                self.assertIn('id="farming-root"', response.content.decode())

    def test_stubPages_renderPlaceholder(self):
        self._login_as_admin()

        for slug, (title, milestone, _) in STUB_PAGES.items():
            with self.subTest(slug=slug):
                response = self.client.get(reverse(f"farming:{slug}"))
                self.assertStatusCode(response, 200)
                content = response.content.decode()
                self.assertIn(title, content)
                self.assertIn(f"Meilenstein {milestone}", content)

    def test_scaleApi_stub_returns501(self):
        response = self.client.get(
            reverse("farming:scale-records-in-harvest", args=["11-2026"])
        )

        self.assertStatusCode(response, 501)
