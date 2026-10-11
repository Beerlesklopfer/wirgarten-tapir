from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.http import Http404
from django.views.generic import TemplateView

from tapir.farming.app_entry import is_farming_enabled
from tapir.wirgarten.constants import Permission


class FarmingTemplateView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    """Base for all pages of the farming app."""

    permission_required = Permission.Farming.VIEW

    def get(self, request, *args, **kwargs):
        # In get(), not dispatch(): the login and permission checks run first.
        if not is_farming_enabled():
            raise Http404("Die Anbau-App ist nicht aktiviert.")
        return super().get(request, *args, **kwargs)


class CockpitView(FarmingTemplateView):
    template_name = "farming/cockpit.html"


class MasterDataView(FarmingTemplateView):
    template_name = "farming/master_data.html"


class DemandPageView(FarmingTemplateView):
    template_name = "farming/demand.html"


# STUB BEGIN [M2-M5] Placeholder pages until the respective milestone is built.
class StubPageView(FarmingTemplateView):
    template_name = "farming/stub_page.html"
    title = ""
    milestone = ""
    description = ""

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            title=self.title, milestone=self.milestone, description=self.description
        )
        return context


STUB_PAGES = {
    "planting-plan": (
        "Anbauplan",
        "M2",
        "Jahreszeitleiste der Sätze und Satz-Assistent mit Rückwärtsrechnung aus dem Bedarf.",
    ),
    "seeds": (
        "Saatgut",
        "M2",
        "Saatgut- und Jungpflanzenbedarf, Saatgutlager und Bestellliste je Lieferant.",
    ),
    "field-plan": (
        "Flächenplan",
        "M3",
        "Hearth-Feldübersicht mit Beet-Overlay, KW-Regler, Fruchtfolge-Ampel und Drag & Drop.",
    ),
    "visualisation": (
        "Visualisierung",
        "M3",
        "Hearth-Projekt hochladen, Screen wählen und Beete im Overlay-Editor zeichnen.",
    ),
    "tasks": ("Aufgaben", "M4", "Aufgabenkalender und -liste mit Zuweisung."),
    "field": ("Feld (mobil)", "M4", "Heute-Ansicht für das Handy: Aufgaben und Ernte."),
    "harvest": (
        "Ernte",
        "M5",
        "Ist-Ernte gegen Plan und Bedarf, Waagen-API-Schlüssel.",
    ),
}
# STUB END [M2-M5]
