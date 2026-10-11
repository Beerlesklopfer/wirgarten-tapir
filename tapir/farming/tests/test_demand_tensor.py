import datetime
from decimal import Decimal

import numpy as np
from django.test import SimpleTestCase

from tapir.farming.services.demand_tensor import DeliveryWeek, DemandTensor

WEEKS = [
    DeliveryWeek(year=2026, week=11, delivery_date=datetime.date(2026, 3, 11)),
    DeliveryWeek(year=2026, week=12, delivery_date=datetime.date(2026, 3, 18)),
]


def build_tensor():
    values = np.zeros((2, 2, 2))
    values[0, 0, 0] = 1.1000000000000003
    values[0, 1, 0] = 0.5
    values[1, 1, 1] = 2.25
    return DemandTensor(
        weeks=WEEKS,
        location_ids=["loc_a", "loc_b"],
        crop_ids=["kale", "leek"],
        values=values,
    )


class TestDemandTensor(SimpleTestCase):
    def test_toEntries_skipsZerosAndRoundsToThreePlaces(self):
        entries = build_tensor().to_entries()

        self.assertEqual(
            [
                (11, "loc_a", "kale", Decimal("1.100")),
                (11, "loc_b", "kale", Decimal("0.500")),
                (12, "loc_b", "leek", Decimal("2.250")),
            ],
            [(e.week, e.pickup_location_id, e.crop_id, e.quantity) for e in entries],
        )

    def test_forLocation_keepsOnlyThatLocation(self):
        entries = build_tensor().for_location("loc_b").to_entries()

        self.assertEqual({"loc_b"}, {entry.pickup_location_id for entry in entries})
        self.assertEqual(2, len(entries))

    def test_forLocation_unknownLocation_returnsNoEntries(self):
        self.assertEqual([], build_tensor().for_location("nowhere").to_entries())

    def test_perCrop_sumsOverLocations(self):
        np.testing.assert_allclose([[1.6, 0.0], [0.0, 2.25]], build_tensor().per_crop())
