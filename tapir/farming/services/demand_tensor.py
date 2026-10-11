import datetime
from dataclasses import dataclass
from decimal import Decimal

import numpy as np

QUANTITY_PLACES = 3


@dataclass(frozen=True)
class DeliveryWeek:
    year: int
    week: int
    delivery_date: datetime.date


@dataclass(frozen=True)
class DemandEntry:
    year: int
    week: int
    delivery_date: datetime.date
    pickup_location_id: str
    crop_id: str
    quantity: Decimal


@dataclass(frozen=True)
class DemandTensor:
    """Demand as a dense array over the axes (delivery week, pickup location, crop).

    The axis labels are sorted, so the entries come out ordered by week, pickup
    location id and crop id. Planting and harvest planning work on the same axes.
    """

    weeks: list[DeliveryWeek]
    location_ids: list[str]
    crop_ids: list[str]
    values: np.ndarray

    def for_location(self, location_id: str) -> "DemandTensor":
        if location_id not in self.location_ids:
            return DemandTensor(
                weeks=self.weeks,
                location_ids=[],
                crop_ids=self.crop_ids,
                values=np.zeros((len(self.weeks), 0, len(self.crop_ids))),
            )
        index = self.location_ids.index(location_id)
        return DemandTensor(
            weeks=self.weeks,
            location_ids=[location_id],
            crop_ids=self.crop_ids,
            values=self.values[:, index : index + 1, :],
        )

    def per_crop(self) -> np.ndarray:
        """Demand summed over all pickup locations, shape (weeks, crops)."""
        return self.values.sum(axis=1)

    def to_entries(self) -> list[DemandEntry]:
        entries = []
        for week_index, location_index, crop_index in zip(*np.nonzero(self.values)):
            delivery_week = self.weeks[week_index]
            value = self.values[week_index, location_index, crop_index]
            entries.append(
                DemandEntry(
                    year=delivery_week.year,
                    week=delivery_week.week,
                    delivery_date=delivery_week.delivery_date,
                    pickup_location_id=self.location_ids[location_index],
                    crop_id=self.crop_ids[crop_index],
                    quantity=Decimal(f"{value:.{QUANTITY_PLACES}f}"),
                )
            )
        return entries
