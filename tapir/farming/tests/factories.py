from decimal import Decimal

import factory

from tapir.configuration.models import TapirParameter, TapirParameterDatatype
from tapir.configuration.parameter import parameter_definition
from tapir.farming.models import Crop, PlantFamily
from tapir.wirgarten.parameter_keys import ParameterKeys


def enable_farming():
    parameter_definition(
        key=ParameterKeys.FARMING_ENABLED,
        label="Anbau-App aktivieren",
        datatype=TapirParameterDatatype.BOOLEAN,
        initial_value=True,
        description="Test",
        category="Test",
    )
    # initial_value only applies on creation, so force the value afterwards.
    TapirParameter.objects.filter(key=ParameterKeys.FARMING_ENABLED).update(
        value="True"
    )


class PlantFamilyFactory(factory.django.DjangoModelFactory[PlantFamily]):
    class Meta:
        model = PlantFamily
        django_get_or_create = ("name",)

    name = factory.Sequence(lambda n: f"Familie {n}")
    rotation_break_years = 3


class CropFactory(factory.django.DjangoModelFactory[Crop]):
    class Meta:
        model = Crop
        django_get_or_create = ("name",)

    name = factory.Sequence(lambda n: f"Kultur {n}")
    family = factory.SubFactory(PlantFamilyFactory)
    harvest_unit = "kg"
    days_to_harvest = 70
    row_spacing_cm = 30
    plant_spacing_cm = 25
    rows_per_bed = 3
    yield_per_plant = Decimal("0.5")
