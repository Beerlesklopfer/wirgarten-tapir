# STUB BEGIN [M2/AP2.2] Backward scheduling of plantings (Sätze).
import datetime
from decimal import Decimal


class PlantingScheduler:
    """Harvest start -> planting date (-days_to_harvest) -> sowing date (-days_in_nursery).

    Plants = demand / yield per plant * (1 + loss); bed metres = plants * plant spacing / rows.
    The succession generator covers a harvest window with plantings every harvest_weeks.
    """

    @classmethod
    def schedule(
        cls, crop, harvest_start: datetime.date, demand: Decimal, variety=None
    ):
        raise NotImplementedError("PlantingScheduler.schedule folgt in M2/AP2.2")

    @classmethod
    def generate_succession(
        cls, crop, harvest_from: datetime.date, harvest_to: datetime.date, variety=None
    ):
        raise NotImplementedError(
            "PlantingScheduler.generate_succession folgt in M2/AP2.2"
        )


# STUB END [M2/AP2.2]
