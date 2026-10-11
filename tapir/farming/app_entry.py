from tapir.configuration.parameter import get_parameter_value
from tapir.core.app_switcher import AppSwitcherEntry
from tapir.wirgarten.constants import Permission
from tapir.wirgarten.parameter_keys import ParameterKeys


def is_farming_enabled(cache: dict | None = None) -> bool:
    # The switcher is rendered on every page, also before the parameter
    # definitions have been imported (fresh installs, tests).
    try:
        return bool(get_parameter_value(ParameterKeys.FARMING_ENABLED, cache=cache))
    except KeyError:
        return False


def is_farming_available(request, cache: dict) -> bool:
    return request.user.has_perm(Permission.Farming.VIEW) and is_farming_enabled(cache)


FARMING_APP = AppSwitcherEntry(
    key="farming",
    name="Anbau",
    material_icon="agriculture",
    url_name="farming:cockpit",
    url_prefix="/farming/",
    is_available=is_farming_available,
    order=20,
)
