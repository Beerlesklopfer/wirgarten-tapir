from django.urls import path

from tapir.farming import viewsets
from tapir.farming.views_scale_api import ScaleApiStubView
from tapir.farming.views_templates import (
    STUB_PAGES,
    CockpitView,
    DemandPageView,
    MasterDataView,
    StubPageView,
)
from rest_framework.routers import DefaultRouter

app_name = "farming"

urlpatterns = [
    path("", CockpitView.as_view(), name="cockpit"),
    path("master-data/", MasterDataView.as_view(), name="master-data"),
    path("demand/", DemandPageView.as_view(), name="demand"),
    path("api/demand/", viewsets.DemandView.as_view(), name="api-demand"),
    path("api/demand/csv/", viewsets.DemandCsvView.as_view(), name="api-demand-csv"),
    path(
        "api/products/", viewsets.FarmingProductListView.as_view(), name="api-products"
    ),
    path(
        "api/pickup-locations/",
        viewsets.FarmingPickupLocationListView.as_view(),
        name="api-pickup-locations",
    ),
    path(
        "api/import-templates/",
        viewsets.ImportTemplatesView.as_view(),
        name="api-import-templates",
    ),
]

# STUB BEGIN [M2-M5] Placeholder pages, replaced milestone by milestone.
urlpatterns += [
    path(
        f"{slug}/",
        StubPageView.as_view(title=title, milestone=milestone, description=description),
        name=slug,
    )
    for slug, (title, milestone, description) in STUB_PAGES.items()
]
# STUB END [M2-M5]

# STUB BEGIN [M5/AP5.2] Scale API paths as in the Micro Farm Planner public API
urlpatterns += [
    path(
        "api/public/records/inHarvest/<str:week_in_year>",
        ScaleApiStubView.as_view(),
        name="scale-records-in-harvest",
    ),
    path("api/public/harvests", ScaleApiStubView.as_view(), name="scale-harvests"),
]
# STUB END [M5/AP5.2]

router = DefaultRouter()
router.register(
    r"api/plant-families", viewsets.PlantFamilyViewSet, basename="plant-families"
)
router.register(r"api/crops", viewsets.CropViewSet, basename="crops")
router.register(r"api/varieties", viewsets.VarietyViewSet, basename="varieties")
router.register(
    r"api/share-contents", viewsets.ShareContentViewSet, basename="share-contents"
)
urlpatterns += router.urls
