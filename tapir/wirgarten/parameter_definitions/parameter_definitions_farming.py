import typing

from tapir.configuration.models import TapirParameterDatatype
from tapir.configuration.parameter import ParameterMeta
from tapir.wirgarten.constants import ParameterCategory
from tapir.wirgarten.parameter_keys import ParameterKeys

if typing.TYPE_CHECKING:
    from tapir.wirgarten.parameters import (
        ParameterDefinitions,
    )

FARMING_PLANNING_BASIS_SUBSCRIPTIONS = "subscriptions"
FARMING_PLANNING_BASIS_CAPACITY = "capacity"
OPTIONS_FARMING_PLANNING_BASIS = [
    (FARMING_PLANNING_BASIS_SUBSCRIPTIONS, "Abgeschlossene Verträge"),
    (FARMING_PLANNING_BASIS_CAPACITY, "Kapazität der Anbauperiode"),
]


class ParameterDefinitionsFarming:
    @classmethod
    def define_all_parameters_farming(cls, importer: "ParameterDefinitions"):
        importer.parameter_definition(
            key=ParameterKeys.FARMING_ENABLED,
            label="Anbau-App aktivieren",
            datatype=TapirParameterDatatype.BOOLEAN,
            initial_value=False,
            description="Aktiviert die Anbauplanung (Kulturen, Sätze, Flächen, Aufgaben und Ernte) als eigene App.",
            category=ParameterCategory.FARMING,
            order_priority=10,
        )

        def farming_enabled(cache):
            from tapir.configuration.parameter import get_parameter_value

            return get_parameter_value(ParameterKeys.FARMING_ENABLED, cache)

        importer.parameter_definition(
            key=ParameterKeys.FARMING_PLANNING_BASIS,
            label="Planungsgrundlage für den Bedarf",
            datatype=TapirParameterDatatype.STRING,
            initial_value=FARMING_PLANNING_BASIS_SUBSCRIPTIONS,
            description="Abgeschlossene Verträge: Bedarf aus den laufenden und automatisch verlängerten Verträgen. "
            "Kapazität: Bedarf aus der geplanten Anzahl Anteile der Anbauperiode, z. B. vor Beginn der Bieterrunde.",
            category=ParameterCategory.FARMING,
            order_priority=5,
            meta=ParameterMeta(
                options=OPTIONS_FARMING_PLANNING_BASIS, show_only_when=farming_enabled
            ),
        )

        importer.parameter_definition(
            key=ParameterKeys.FARMING_SAFETY_MARGIN_PERCENT,
            label="Sicherheitszuschlag auf den Bedarf (%)",
            datatype=TapirParameterDatatype.INTEGER,
            initial_value=10,
            description="Wird auf den berechneten Bedarf aufgeschlagen, um Ausfälle und Schwankungen abzufangen.",
            category=ParameterCategory.FARMING,
            order_priority=4,
            meta=ParameterMeta(show_only_when=farming_enabled),
        )

        importer.parameter_definition(
            key=ParameterKeys.FARMING_EXPECTED_JOKER_PERCENT,
            label="Erwartete Joker-Quote (%)",
            datatype=TapirParameterDatatype.INTEGER,
            initial_value=0,
            description="Anteil der Lieferungen, die erfahrungsgemäß per Joker ausgesetzt werden. "
            "Wird nur für Wochen angewendet, für die noch keine Joker eingetragen sind.",
            category=ParameterCategory.FARMING,
            order_priority=3,
            meta=ParameterMeta(show_only_when=farming_enabled),
        )
