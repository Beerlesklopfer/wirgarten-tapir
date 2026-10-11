# STUB BEGIN [M3/AP3.2] Import of Hearth Studio projects (.hearth, format v2).
class HearthImportError(ValueError):
    pass


class HearthProjectImporter:
    """Parses a .hearth v2 file with defusedxml. Keeps symbols, drawings and screens;
    drops users (password hashes), assets, scripts, settings, vars, dialogs, menus,
    logic placements, wires and every script."""

    @classmethod
    def import_file(cls, file, imported_by=None):
        raise NotImplementedError("HearthProjectImporter folgt in M3/AP3.2")


# STUB END [M3/AP3.2]
