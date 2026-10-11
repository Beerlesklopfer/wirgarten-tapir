from rest_framework import serializers

from tapir.farming.models import Crop, PlantFamily, ShareContent, Variety
from tapir.wirgarten.models import PickupLocation, Product


class PlantFamilySerializer(serializers.ModelSerializer):
    class Meta:
        model = PlantFamily
        fields = ["id", "name", "botanical_name", "rotation_break_years", "color"]


class VarietySerializer(serializers.ModelSerializer):
    class Meta:
        model = Variety
        fields = [
            "id",
            "crop",
            "name",
            "supplier",
            "article_number",
            "days_in_nursery",
            "days_to_harvest",
            "harvest_weeks",
            "yield_per_plant",
            "thousand_kernel_weight_g",
            "notes",
            "is_active",
        ]


class CropSerializer(serializers.ModelSerializer):
    family_name = serializers.CharField(source="family.name", read_only=True)

    class Meta:
        model = Crop
        fields = [
            "id",
            "name",
            "family",
            "family_name",
            "color",
            "harvest_unit",
            "default_method",
            "days_in_nursery",
            "days_to_harvest",
            "harvest_weeks",
            "row_spacing_cm",
            "plant_spacing_cm",
            "rows_per_bed",
            "yield_per_plant",
            "loss_percent",
            "seeds_per_hole",
            "thousand_kernel_weight_g",
            "germination_percent",
            "is_storable",
            "notes",
            "is_active",
        ]


class ShareContentSerializer(serializers.ModelSerializer):
    class Meta:
        model = ShareContent
        fields = [
            "id",
            "product",
            "crop",
            "valid_from",
            "valid_to",
            "quantity_per_share",
        ]

    def validate(self, attrs):
        valid_from = attrs.get("valid_from", getattr(self.instance, "valid_from", None))
        valid_to = attrs.get("valid_to", getattr(self.instance, "valid_to", None))
        if valid_from and valid_to and valid_from > valid_to:
            raise serializers.ValidationError(
                {"valid_to": "Das Ende darf nicht vor dem Beginn liegen."}
            )
        return attrs


class FarmingProductSerializer(serializers.ModelSerializer):
    type_name = serializers.CharField(source="type.name", read_only=True)

    class Meta:
        model = Product
        fields = ["id", "name", "type_name"]


class FarmingPickupLocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = PickupLocation
        fields = ["id", "name"]


class DemandEntrySerializer(serializers.Serializer):
    year = serializers.IntegerField()
    week = serializers.IntegerField()
    delivery_date = serializers.DateField()
    pickup_location_id = serializers.CharField()
    crop_id = serializers.CharField()
    quantity = serializers.DecimalField(max_digits=12, decimal_places=3)


class TemplateImportResultSerializer(serializers.Serializer):
    families_created = serializers.IntegerField()
    families_updated = serializers.IntegerField()
    crops_created = serializers.IntegerField()
    crops_updated = serializers.IntegerField()
    crops_skipped = serializers.IntegerField()
