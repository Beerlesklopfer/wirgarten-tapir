import colorsys
import json
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from django.db import transaction

from tapir.farming.models import Crop, PlantFamily

TEMPLATES_PATH = (
    Path(__file__).resolve().parent.parent / "fixtures" / "farming_templates.json"
)


@dataclass
class TemplateImportResult:
    families_created: int = 0
    families_updated: int = 0
    crops_created: int = 0
    crops_updated: int = 0
    crops_skipped: int = 0


class FarmingTemplateImporter:
    """Imports the bundled starter set of plant families and crops.

    Matching is by name. Existing entries are only changed with update=True,
    so the farm's own adjustments survive a repeated import.
    """

    @staticmethod
    def load_templates(path: Path = TEMPLATES_PATH) -> dict:
        with open(path, encoding="utf-8") as file:
            return json.load(file)

    @classmethod
    @transaction.atomic
    def import_templates(
        cls, update: bool = False, data: dict | None = None
    ) -> TemplateImportResult:
        data = data if data is not None else cls.load_templates()
        result = TemplateImportResult()

        families = {}
        for family_data in data["families"]:
            family, created = PlantFamily.objects.get_or_create(
                name=family_data["name"], defaults=family_data
            )
            if created:
                result.families_created += 1
            elif update:
                for field, value in family_data.items():
                    setattr(family, field, value)
                family.save()
                result.families_updated += 1
            families[family.name] = family

        crops_per_family: dict[str, int] = {}
        for crop_data in data["crops"]:
            fields = dict(crop_data)
            family = families.get(fields["family"]) or PlantFamily.objects.get(
                name=fields["family"]
            )
            fields["family"] = family
            for decimal_field in ["yield_per_plant", "thousand_kernel_weight_g"]:
                if fields.get(decimal_field) is not None:
                    fields[decimal_field] = Decimal(str(fields[decimal_field]))
            index = crops_per_family.get(family.name, 0)
            crops_per_family[family.name] = index + 1
            fields.setdefault("color", cls.shade(family.color, index))

            crop = Crop.objects.filter(name=fields["name"]).first()
            if crop is None:
                Crop.objects.create(**fields)
                result.crops_created += 1
            elif update:
                for field, value in fields.items():
                    setattr(crop, field, value)
                crop.save()
                result.crops_updated += 1
            else:
                result.crops_skipped += 1

        return result

    @staticmethod
    def shade(hex_color: str, index: int) -> str:
        """Variations of the family colour, so crops of one family stay recognisable."""
        red, green, blue = (int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5))
        hue, lightness, saturation = colorsys.rgb_to_hls(red, green, blue)
        steps = [0.0, -0.12, 0.12, -0.22, 0.2, -0.06, 0.06, 0.16]
        lightness = min(0.85, max(0.2, lightness + steps[index % len(steps)]))
        red, green, blue = colorsys.hls_to_rgb(hue, lightness, saturation)
        return "#{:02x}{:02x}{:02x}".format(
            round(red * 255), round(green * 255), round(blue * 255)
        )
