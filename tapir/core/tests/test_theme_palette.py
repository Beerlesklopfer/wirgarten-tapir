from django.template import Context, Template
from django.urls import reverse

from tapir.core.services.theme_palette_service import (
    ThemePaletteError,
    ThemePaletteService,
)
from tapir.wirgarten.tests.test_utils import TapirIntegrationTest, TapirUnitTest


class TestThemePaletteNormalize(TapirUnitTest):
    def test_normalize_empty_fillsDefaultsAndAccentsFromPrimary(self):
        palette = ThemePaletteService.normalize({"colors": {"primary": "#112233"}})

        self.assertEqual("#112233", palette["colors"]["primary"])
        self.assertEqual("#112233", palette["apps"]["farming"]["accent"])
        self.assertFalse(palette["features"]["typography"])

    def test_normalize_cssInjectionInColor_raises(self):
        with self.assertRaises(ThemePaletteError):
            ThemePaletteService.normalize({"colors": {"primary": "red;}body{x:1"}})

    def test_normalize_cssInjectionInAccent_raises(self):
        with self.assertRaises(ThemePaletteError):
            ThemePaletteService.normalize(
                {"apps": {"farming": {"accent": "#fff;}*{display:none"}}}
            )

    def test_normalize_unknownFeature_raises(self):
        with self.assertRaises(ThemePaletteError):
            ThemePaletteService.normalize({"features": {"blink": True}})

    def test_hasPalette_unknownTheme_false(self):
        self.assertFalse(ThemePaletteService.has_palette("../../etc"))
        self.assertFalse(ThemePaletteService.has_palette("doesnotexist"))


class TestThemeCssView(TapirIntegrationTest):
    def test_get_themeWithPalette_rendersTokens(self):
        response = self.client.get(reverse("core:theme_css", args=["akv"]))

        self.assertStatusCode(response, 200)
        self.assertTrue(response["Content-Type"].startswith("text/css"))
        css = response.content.decode()
        self.assertIn("--primary: #267c1d;", css)
        self.assertIn("--app-accent-farming: #267c1d;", css)
        self.assertIn("font-size: 39px", css)
        self.assertNotIn("{%", css)

    def test_get_themeWithoutFeatures_onlyBaseRules(self):
        response = self.client.get(reverse("core:theme_css", args=["test"]))

        self.assertStatusCode(response, 200)
        css = response.content.decode()
        self.assertIn(".custom-sidebar", css)
        self.assertNotIn("font-size: 39px", css)

    def test_get_themeWithoutPalette_returns404(self):
        response = self.client.get(reverse("core:theme_css", args=["wirgarten"]))

        self.assertStatusCode(response, 404)


class TestThemeCssUrlTag(TapirUnitTest):
    def render(self, theme):
        return Template("{% load tapir_static %}{% theme_css_url theme %}").render(
            Context({"theme": theme})
        )

    def test_themeCssUrl_withPalette_pointsToRenderedStylesheet(self):
        self.assertTrue(self.render("akv").startswith("/core/theme/akv.css?v="))

    def test_themeCssUrl_withoutPalette_pointsToCustomCss(self):
        self.assertRegex(
            self.render("wirgarten"),
            r"core/themes/wirgarten/css/custom(\.[0-9a-f]+)?\.css\?v=",
        )
