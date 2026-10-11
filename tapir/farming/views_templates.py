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
