# STUB BEGIN [M3/AP3.2] Composes a screen SVG from its placements (port of Hearth place()).
class HearthScreenComposer:
    """One <g id=placement transform=matrix(...)> per placement in document order,
    with script/metadata/hearth-*/editor-only removed and :root styles turned into
    inline CSS variables; the result is sanitised against an SVG allowlist."""

    @classmethod
    def compose(cls, project_xml, screen_id: str) -> str:
        raise NotImplementedError("HearthScreenComposer folgt in M3/AP3.2")


# STUB END [M3/AP3.2]
