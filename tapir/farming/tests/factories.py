from tapir.configuration.models import TapirParameter, TapirParameterDatatype
from tapir.configuration.parameter import parameter_definition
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
