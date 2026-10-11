"""Registry for the apps a user can switch between in the navbar.

Each app (member management, farming, ...) has its own start page, its own
sidebar and is recognised by the URL prefix of the current page. Apps register
themselves in their AppConfig.ready().
"""

from dataclasses import dataclass
from typing import Callable

from django.urls import reverse

from tapir.wirgarten.constants import Permission


@dataclass(frozen=True)
class AppSwitcherEntry:
    key: str
    name: str
    material_icon: str
    url_name: str
    url_prefix: str
    is_available: Callable[..., bool]
    order: int = 0

    @property
    def url(self) -> str:
        return reverse(self.url_name)


def _is_members_available(request, cache: dict) -> bool:
    return request.user.has_perm(Permission.Coop.VIEW)


# The member management has no own prefix: it is active on every page that no
# other app claims.
MEMBERS_APP = AppSwitcherEntry(
    key="members",
    name="Mitglieder",
    material_icon="groups",
    url_name="index",
    url_prefix="/",
    is_available=_is_members_available,
    order=10,
)

_registry: dict[str, AppSwitcherEntry] = {MEMBERS_APP.key: MEMBERS_APP}


def register_app(entry: AppSwitcherEntry) -> None:
    _registry[entry.key] = entry


def get_registered_apps() -> list[AppSwitcherEntry]:
    return sorted(_registry.values(), key=lambda entry: entry.order)


def get_available_apps(request, cache: dict) -> list[AppSwitcherEntry]:
    if not request.user.is_authenticated:
        return []
    return [
        entry for entry in get_registered_apps() if entry.is_available(request, cache)
    ]


def get_app_for_path(path: str) -> AppSwitcherEntry:
    matching = [
        entry for entry in get_registered_apps() if path.startswith(entry.url_prefix)
    ]
    return max(matching, key=lambda entry: len(entry.url_prefix), default=MEMBERS_APP)


def get_active_app(request, cache: dict) -> AppSwitcherEntry | None:
    """The app of the current page, or None if the user may not use it."""
    if not request.user.is_authenticated:
        return None
    entry = get_app_for_path(request.path)
    return entry if entry.is_available(request, cache) else None
