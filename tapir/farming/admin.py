from django.contrib import admin

from tapir.farming.models import Crop, PlantFamily, ShareContent, Variety


@admin.register(PlantFamily)
class PlantFamilyAdmin(admin.ModelAdmin):
    list_display = ["name", "botanical_name", "rotation_break_years"]
    search_fields = ["name", "botanical_name"]


class VarietyInline(admin.TabularInline):
    model = Variety
    extra = 0


@admin.register(Crop)
class CropAdmin(admin.ModelAdmin):
    list_display = ["name", "family", "harvest_unit", "default_method", "is_active"]
    list_filter = ["family", "default_method", "is_active"]
    search_fields = ["name"]
    inlines = [VarietyInline]


@admin.register(ShareContent)
class ShareContentAdmin(admin.ModelAdmin):
    list_display = ["product", "crop", "valid_from", "valid_to", "quantity_per_share"]
    list_filter = ["product", "crop"]
