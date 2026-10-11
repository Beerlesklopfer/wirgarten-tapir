from django.urls import path

from tapir.farming.views_templates import CockpitView

app_name = "farming"

urlpatterns = [
    path("", CockpitView.as_view(), name="cockpit"),
]
