# STUB BEGIN [M3/AP3.5] State of every bed shape for the Hearth overlay.
import datetime


class FieldStateService:
    """Per BedShape at a date: crop and colour, planting status, rotation light,
    open tasks and harvest progress."""

    @classmethod
    def get_state(cls, screen, reference_date: datetime.date):
        raise NotImplementedError("FieldStateService folgt in M3/AP3.5")


# STUB END [M3/AP3.5]
