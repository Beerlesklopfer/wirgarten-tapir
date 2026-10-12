from unittest.mock import patch

from django.urls import reverse

from tapir.accounts.models import TapirUser
from tapir.core.app_switcher import MEMBERS_APP, get_app_for_path
from tapir.farming.tests.factories import enable_farming
from tapir.wirgarten.constants import Permission
from tapir.wirgarten.parameters import ParameterDefinitions
from tapir.wirgarten.tests.factories import MemberFactory
from tapir.wirgarten.tests.test_utils import TapirIntegrationTest, TapirUnitTest


def grant_only(*permissions):
    """has_perm always returns is_superuser during tests, this grants single roles."""
    return patch.object(
        TapirUser,
        "has_perm",
        lambda self, perm, obj=None: perm in permissions,
    )


class TestAppForPath(TapirUnitTest):
    def test_getAppForPath_farmingPrefix_returnsFarming(self):
        self.assertEqual("farming", get_app_for_path("/farming/").key)
        self.assertEqual("farming", get_app_for_path("/farming/api/crops/").key)

    def test_getAppForPath_otherPath_returnsMembers(self):
        self.assertEqual(MEMBERS_APP, get_app_for_path("/wirgarten/members"))
        self.assertEqual(MEMBERS_APP, get_app_for_path("/farmingfoo"))


class TestFarmingWithoutParameters(TapirIntegrationTest):
    def test_cockpit_parameterNotImported_returns404(self):
        # The parameter row does not exist at all, e.g. before parameter_definitions ran.
        self._login_as_admin()

        response = self.client.get(reverse("farming:cockpit"))

        self.assertStatusCode(response, 404)


class TestFarmingNavigation(TapirIntegrationTest):
    @classmethod
    def setUpTestData(cls):
        ParameterDefinitions().import_definitions(bulk_create=True)

    def setUp(self):
        super().setUp()
        self.cockpit_url = reverse("farming:cockpit")

    def test_cockpit_farmingDisabled_returns404(self):
        self._login_as_admin()

        response = self.client.get(self.cockpit_url)

        self.assertStatusCode(response, 404)

    def test_cockpit_withoutPermission_returns403(self):
        enable_farming()
        self.client.force_login(MemberFactory.create(is_superuser=False))

        response = self.client.get(self.cockpit_url)

        self.assertStatusCode(response, 403)

    def test_cockpit_admin_showsFarmingSidebarAndSwitcher(self):
        enable_farming()
        self._login_as_admin()

        response = self.client.get(self.cockpit_url)

        self.assertStatusCode(response, 200)
        content = response.content.decode()
        self.assertIn('data-app="farming"', content)
        self.assertIn('id="farming-root"', content)
        self.assertIn('id="sidebar"', content)
        self.assertIn("app-switcher", content)
        self.assertIn('href="/farming/"', content)
        # The member management sidebar is not part of the farming app.
        self.assertNotIn(reverse("wirgarten:exported_files_list"), content)

    def test_cockpit_onlyFarmingView_showsSidebarWithoutSwitcher(self):
        enable_farming()
        self.client.force_login(MemberFactory.create(is_superuser=False))

        with grant_only(Permission.Farming.VIEW):
            response = self.client.get(self.cockpit_url)

        self.assertStatusCode(response, 200)
        content = response.content.decode()
        self.assertIn('id="sidebar"', content)
        self.assertNotIn("app-switcher", content)

    def test_memberPage_admin_switcherMarksMembersActive(self):
        enable_farming()
        self._login_as_admin()

        response = self.client.get(reverse("wirgarten:exported_files_list"))

        self.assertStatusCode(response, 200)
        content = response.content.decode()
        self.assertIn('data-app="members"', content)
        self.assertIn("app-switcher", content)
        self.assertIn(reverse("wirgarten:exported_files_list"), content)

    def test_memberPage_farmingDisabled_noSwitcher(self):
        self._login_as_admin()

        response = self.client.get(reverse("wirgarten:exported_files_list"))

        self.assertStatusCode(response, 200)
        self.assertNotIn("app-switcher", response.content.decode())

    def test_index_userWithoutMembershipOnlyFarmingView_redirectsToFarming(self):
        enable_farming()
        user = TapirUser.objects.create(
            username="gaertner@example.org", email="gaertner@example.org"
        )
        self.client.force_login(user)

        with grant_only(Permission.Farming.VIEW):
            response = self.client.get(reverse("index"))

        self.assertRedirects(response, self.cockpit_url, fetch_redirect_response=False)

    def test_index_memberOnlyFarmingView_redirectsToMemberPage(self):
        enable_farming()
        member = MemberFactory.create(is_superuser=False)
        self.client.force_login(member)

        with grant_only(Permission.Farming.VIEW):
            response = self.client.get(reverse("index"))

        self.assertStatusCode(response, 302)
        self.assertIn(
            reverse("wirgarten:member_detail", kwargs={"pk": member.id}),
            response.url,
        )

    def test_cockpit_userWithoutMembershipOnlyFarmingView_rendersPage(self):
        enable_farming()
        user = TapirUser.objects.create(
            username="gaertner@example.org", email="gaertner@example.org"
        )
        self.client.force_login(user)

        with grant_only(Permission.Farming.VIEW):
            response = self.client.get(self.cockpit_url)

        self.assertStatusCode(response, 200)
        self.assertNotIn("app-switcher", response.content.decode())
