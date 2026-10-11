import csv
import datetime

from django.db.models import ProtectedError
from django.http import HttpResponse
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status, viewsets
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from tapir.farming.models import Crop, PlantFamily, ShareContent, Variety
from tapir.farming.permissions import (
    FARMING_MANAGE_PERMISSIONS,
    FARMING_READ_PERMISSIONS,
)
from tapir.farming.serializers import (
    CropSerializer,
    DemandEntrySerializer,
    FarmingPickupLocationSerializer,
    FarmingProductSerializer,
    PlantFamilySerializer,
    ShareContentSerializer,
    TemplateImportResultSerializer,
    VarietySerializer,
)
from tapir.farming.services.share_demand_service import ShareDemandService
from tapir.farming.services.template_importer import FarmingTemplateImporter
from tapir.wirgarten.models import PickupLocation, Product
from tapir.wirgarten.parameter_definitions.parameter_definitions_farming import (
    OPTIONS_FARMING_PLANNING_BASIS,
)

MAX_DEMAND_DAYS = 400


class ProtectedDeleteConflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "Der Eintrag wird noch verwendet und kann nicht gelöscht werden."


class FarmingModelViewSet(viewsets.ModelViewSet):
    """Read with farming.view, write with farming.manage."""

    permission_classes = FARMING_READ_PERMISSIONS

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError:
            raise ProtectedDeleteConflict()


class PlantFamilyViewSet(FarmingModelViewSet):
    queryset = PlantFamily.objects.all()
    serializer_class = PlantFamilySerializer


class CropViewSet(FarmingModelViewSet):
    queryset = Crop.objects.select_related("family")
    serializer_class = CropSerializer


class VarietyViewSet(FarmingModelViewSet):
    queryset = Variety.objects.select_related("crop")
    serializer_class = VarietySerializer

    @extend_schema(parameters=[OpenApiParameter(name="crop", type=str)])
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def get_queryset(self):
        queryset = super().get_queryset()
        crop_id = self.request.query_params.get("crop")
        return queryset.filter(crop_id=crop_id) if crop_id else queryset


class ShareContentViewSet(FarmingModelViewSet):
    queryset = ShareContent.objects.select_related("product", "crop")
    serializer_class = ShareContentSerializer


class FarmingProductListView(APIView):
    permission_classes = FARMING_READ_PERMISSIONS

    @extend_schema(responses={200: FarmingProductSerializer(many=True)})
    def get(self, request: Request):
        products = Product.objects.filter(deleted=False).select_related("type")
        return Response(FarmingProductSerializer(products, many=True).data)


class FarmingPickupLocationListView(APIView):
    permission_classes = FARMING_READ_PERMISSIONS

    @extend_schema(responses={200: FarmingPickupLocationSerializer(many=True)})
    def get(self, request: Request):
        locations = PickupLocation.objects.order_by("name")
        return Response(FarmingPickupLocationSerializer(locations, many=True).data)


DEMAND_PARAMETERS = [
    OpenApiParameter(name="start_date", type=datetime.date, required=True),
    OpenApiParameter(name="end_date", type=datetime.date, required=True),
    OpenApiParameter(name="pickup_location_id", type=str, required=False),
    OpenApiParameter(
        name="planning_basis",
        type=str,
        required=False,
        enum=[value for value, _ in OPTIONS_FARMING_PLANNING_BASIS],
    ),
]


def get_demand_from_request(request: Request):
    try:
        start_date = datetime.date.fromisoformat(request.query_params["start_date"])
        end_date = datetime.date.fromisoformat(request.query_params["end_date"])
    except (KeyError, ValueError):
        raise ValidationError("start_date und end_date im Format JJJJ-MM-TT angeben.")
    if end_date < start_date:
        raise ValidationError("end_date darf nicht vor start_date liegen.")
    if (end_date - start_date).days > MAX_DEMAND_DAYS:
        raise ValidationError(f"Höchstens {MAX_DEMAND_DAYS} Tage auf einmal.")
    planning_basis = request.query_params.get("planning_basis") or None
    if planning_basis not in [None, *[v for v, _ in OPTIONS_FARMING_PLANNING_BASIS]]:
        raise ValidationError("Unbekannte Planungsgrundlage.")

    return ShareDemandService.get_demand(
        start_date=start_date,
        end_date=end_date,
        cache={},
        pickup_location_id=request.query_params.get("pickup_location_id") or None,
        planning_basis=planning_basis,
    )


class DemandView(APIView):
    permission_classes = FARMING_READ_PERMISSIONS

    @extend_schema(
        parameters=DEMAND_PARAMETERS,
        responses={200: DemandEntrySerializer(many=True)},
    )
    def get(self, request: Request):
        entries = get_demand_from_request(request)
        return Response(DemandEntrySerializer(entries, many=True).data)


class DemandCsvView(APIView):
    permission_classes = FARMING_READ_PERMISSIONS

    @extend_schema(parameters=DEMAND_PARAMETERS, responses={200: str})
    def get(self, request: Request):
        entries = get_demand_from_request(request)
        crops = {crop.id: crop for crop in Crop.objects.all()}
        locations = {
            location.id: location.name for location in PickupLocation.objects.all()
        }

        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="bedarf.csv"'
        response.write("﻿")  # Excel needs the BOM to read UTF-8
        writer = csv.writer(response, delimiter=";")
        writer.writerow(
            ["Jahr", "KW", "Liefertag", "Verteilstation", "Kultur", "Menge", "Einheit"]
        )
        for entry in entries:
            crop = crops[entry.crop_id]
            writer.writerow(
                [
                    entry.year,
                    entry.week,
                    entry.delivery_date.isoformat(),
                    locations.get(entry.pickup_location_id, entry.pickup_location_id),
                    crop.name,
                    str(entry.quantity).replace(".", ","),
                    crop.harvest_unit,
                ]
            )
        return response


class ImportTemplatesView(APIView):
    permission_classes = FARMING_MANAGE_PERMISSIONS

    @extend_schema(
        parameters=[OpenApiParameter(name="update", type=bool, required=False)],
        request=None,
        responses={200: TemplateImportResultSerializer},
    )
    def post(self, request: Request):
        update = request.query_params.get("update", "false").lower() == "true"
        result = FarmingTemplateImporter.import_templates(update=update)
        return Response(TemplateImportResultSerializer(result).data)
