"""Colour schemes from a palette instead of a hand-copied custom.css.

A theme opts in by adding core/themes/<code>/palette.json. The stylesheet is
then rendered from core/theme.css with the palette's tokens; themes without a
palette keep using their custom.css.
"""

import json
import re
from functools import lru_cache

from django.contrib.staticfiles import finders

from tapir.core.config import THEME_OPTIONS

HEX_COLOR = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
FONT_FAMILY = re.compile(r"^[\w\s,'\"-]+$")

DEFAULT_COLORS = {
    "primary": "#267c1d",
    "secondary": "#6c757d",
    "platinum": "#e9e7e5",
    "active": "#cfe8c9",
    "text": "#000000",
    "step": "#006633",
}
DEFAULT_FEATURES = {
    "typography": False,
    "buttons": False,
    "tables": False,
    "widgets": False,
}
APP_KEYS = ["members", "farming"]


class ThemePaletteError(ValueError):
    pass


class ThemePaletteService:
    @staticmethod
    def is_known_theme(theme: str) -> bool:
        return theme in {code for code, _ in THEME_OPTIONS}

    @staticmethod
    def palette_path(theme: str) -> str | None:
        if not ThemePaletteService.is_known_theme(theme):
            return None
        return finders.find(f"core/themes/{theme}/palette.json")

    @staticmethod
    def has_palette(theme: str) -> bool:
        return ThemePaletteService.palette_path(theme) is not None

    @staticmethod
    @lru_cache(maxsize=64)
    def load_palette(theme: str) -> dict:
        path = ThemePaletteService.palette_path(theme)
        if path is None:
            raise ThemePaletteError(f"Theme '{theme}' has no palette.json")
        with open(path, encoding="utf-8") as file:
            return ThemePaletteService.normalize(json.load(file))

    @staticmethod
    def normalize(raw: dict) -> dict:
        """Fills defaults and validates every value that ends up in the CSS."""
        colors = {**DEFAULT_COLORS, **raw.get("colors", {})}
        for name, value in colors.items():
            if not HEX_COLOR.match(str(value)):
                raise ThemePaletteError(f"Invalid colour for '{name}': {value!r}")

        apps = {}
        for key in APP_KEYS:
            accent = raw.get("apps", {}).get(key, {}).get("accent", colors["primary"])
            if not HEX_COLOR.match(str(accent)):
                raise ThemePaletteError(f"Invalid accent for app '{key}': {accent!r}")
            apps[key] = {"accent": accent}

        font_family = raw.get("font_family", "")
        if font_family and not FONT_FAMILY.match(font_family):
            raise ThemePaletteError(f"Invalid font family: {font_family!r}")

        features = {**DEFAULT_FEATURES, **raw.get("features", {})}
        unknown = set(features) - set(DEFAULT_FEATURES)
        if unknown:
            raise ThemePaletteError(f"Unknown features: {sorted(unknown)}")

        return {
            "colors": colors,
            "apps": apps,
            "font_family": font_family,
            "features": {key: bool(value) for key, value in features.items()},
        }
