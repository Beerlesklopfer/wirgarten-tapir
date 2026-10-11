from django.core.exceptions import ValidationError
from django.core.validators import (
    MaxValueValidator,
    MinValueValidator,
    RegexValidator,
)
from django.db import models

from tapir.core.models import TapirModel
from tapir.wirgarten.models import Product

hex_color_validator = RegexValidator(
    r"^#[0-9a-fA-F]{6}$", "Farbe als Hex-Wert angeben, z. B. #4caf50."
)
percent_validators = [MinValueValidator(0), MaxValueValidator(100)]


class HarvestUnit(models.TextChoices):
    # Same unit codes as the harvest scale API of other planners.
    GRAM = "g", "Gramm"
    KILOGRAM = "kg", "Kilogramm"
    PIECE = "S", "Stück"
    BUNCH = "B", "Bund"


class CultivationMethod(models.TextChoices):
    DIRECT_SOWING = "direct", "Direktsaat"
    TRANSPLANT = "transplant", "Pflanzung (Jungpflanze)"


class PlantFamily(TapirModel):
    name = models.CharField(max_length=100, unique=True)
    botanical_name = models.CharField(max_length=100, blank=True)
    rotation_break_years = models.PositiveSmallIntegerField(
        default=3,
        help_text="Anbaupause: so viele Jahre soll diese Familie nicht auf demselben Beet stehen.",
    )
    color = models.CharField(
        max_length=7, default="#8bc34a", validators=[hex_color_validator]
    )

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Crop(TapirModel):
    """A crop (Kultur) with the farm-specific default values used for planning."""

    name = models.CharField(max_length=100, unique=True)
    family = models.ForeignKey(
        PlantFamily, on_delete=models.PROTECT, related_name="crops"
    )
    color = models.CharField(
        max_length=7, default="#4caf50", validators=[hex_color_validator]
    )
    harvest_unit = models.CharField(
        max_length=2, choices=HarvestUnit.choices, default=HarvestUnit.KILOGRAM
    )
    default_method = models.CharField(
        max_length=10,
        choices=CultivationMethod.choices,
        default=CultivationMethod.TRANSPLANT,
    )
    days_in_nursery = models.PositiveSmallIntegerField(
        default=0, help_text="Anzuchtdauer bis zur Pflanzung (0 bei Direktsaat)."
    )
    days_to_harvest = models.PositiveSmallIntegerField(
        help_text="Tage von Pflanzung bzw. Direktsaat bis Erntebeginn."
    )
    harvest_weeks = models.PositiveSmallIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        help_text="Wie viele Wochen ein Satz beerntet werden kann.",
    )
    row_spacing_cm = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    plant_spacing_cm = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)], help_text="Abstand in der Reihe."
    )
    rows_per_bed = models.PositiveSmallIntegerField(
        default=1, validators=[MinValueValidator(1)]
    )
    yield_per_plant = models.DecimalField(
        max_digits=8,
        decimal_places=3,
        help_text="Ertrag je Pflanze (bei Direktsaat je Saatstelle) in der Ernteeinheit.",
    )
    loss_percent = models.PositiveSmallIntegerField(
        default=10, validators=percent_validators, help_text="Erwarteter Ausfall."
    )
    seeds_per_hole = models.PositiveSmallIntegerField(
        default=1, validators=[MinValueValidator(1)]
    )
    thousand_kernel_weight_g = models.DecimalField(
        max_digits=8, decimal_places=3, null=True, blank=True, help_text="TKG in Gramm."
    )
    germination_percent = models.PositiveSmallIntegerField(
        default=85, validators=percent_validators
    )
    is_storable = models.BooleanField(
        default=False,
        help_text="Lagerkultur: wird nach der Feldernte über weitere Wochen ausgeliefert.",
    )
    notes = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Variety(TapirModel):
    """A variety (Sorte). Empty override fields fall back to the crop's values."""

    crop = models.ForeignKey(Crop, on_delete=models.CASCADE, related_name="varieties")
    name = models.CharField(max_length=100)
    supplier = models.CharField(max_length=100, blank=True)
    article_number = models.CharField(max_length=50, blank=True)
    days_in_nursery = models.PositiveSmallIntegerField(null=True, blank=True)
    days_to_harvest = models.PositiveSmallIntegerField(null=True, blank=True)
    harvest_weeks = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MinValueValidator(1)]
    )
    yield_per_plant = models.DecimalField(
        max_digits=8, decimal_places=3, null=True, blank=True
    )
    thousand_kernel_weight_g = models.DecimalField(
        max_digits=8, decimal_places=3, null=True, blank=True
    )
    notes = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    OVERRIDABLE_FIELDS = [
        "days_in_nursery",
        "days_to_harvest",
        "harvest_weeks",
        "yield_per_plant",
        "thousand_kernel_weight_g",
    ]

    class Meta:
        ordering = ["crop__name", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["crop", "name"], name="farming_unique_variety_per_crop"
            )
        ]

    def effective(self, field: str):
        value = getattr(self, field)
        return getattr(self.crop, field) if value is None else value

    def __str__(self):
        return f"{self.crop.name} – {self.name}"


class ShareContent(TapirModel):
    """How much of a crop one unit of a product (e.g. "Ernteanteil M") contains per delivery."""

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="farming_share_contents"
    )
    crop = models.ForeignKey(
        Crop, on_delete=models.CASCADE, related_name="share_contents"
    )
    valid_from = models.DateField()
    valid_to = models.DateField()
    quantity_per_share = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        validators=[MinValueValidator(0)],
        help_text="Menge je Anteil und Lieferung in der Ernteeinheit der Kultur.",
    )

    class Meta:
        ordering = ["valid_from", "crop__name"]
        indexes = [
            models.Index(
                fields=["valid_from", "valid_to"], name="farming_sharecontent_dates"
            )
        ]

    def clean(self):
        if self.valid_from and self.valid_to and self.valid_from > self.valid_to:
            raise ValidationError("Das Ende darf nicht vor dem Beginn liegen.")

    def __str__(self):
        return f"{self.product.name}: {self.quantity_per_share} {self.crop.harvest_unit} {self.crop.name}"
