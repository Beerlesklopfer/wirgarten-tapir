from django.http import Http404, HttpResponse
from django.template.loader import render_to_string
from django.views import View

from tapir.core.services.theme_palette_service import ThemePaletteService


class ThemeCssView(View):
    """The stylesheet of a theme, rendered from its palette.json."""

    def get(self, request, theme: str):
        if not ThemePaletteService.has_palette(theme):
            raise Http404(f"Theme '{theme}' has no palette.")
        css = render_to_string(
            "core/theme.css",
            {"theme": theme, "palette": ThemePaletteService.load_palette(theme)},
        )
        response = HttpResponse(css, content_type="text/css; charset=utf-8")
        # The URL carries the Tapir version, so the stylesheet can be cached for long.
        response["Cache-Control"] = "public, max-age=86400"
        return response
