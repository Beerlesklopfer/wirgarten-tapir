import datetime
from decimal import Decimal

from tapir.deliveries.models import Joker
from tapir.farming.models import ShareContent
from tapir.farming.services.share_demand_service import ShareDemandService
from tapir.farming.tests.factories import CropFactory
from tapir.wirgarten.constants import WEEKLY
from tapir.wirgarten.parameter_definitions.parameter_definitions_farming import (
    FARMING_PLANNING_BASIS_CAPACITY,
    FARMING_PLANNING_BASIS_SUBSCRIPTIONS,
)
from tapir.wirgarten.parameter_keys import ParameterKeys
from tapir.wirgarten.parameters import ParameterDefinitions
from tapir.wirgarten.tests.factories import (
    GrowingPeriodFactory,
    MemberFactory,
    MemberPickupLocationFactory,
    PickupLocationFactory,
    ProductCapacityFactory,
    ProductFactory,
    ProductPriceFactory,
    ProductTypeFactory,
    SubscriptionFactory,
)
from tapir.wirgarten.tests.test_utils import TapirIntegrationTest

WEEK_START = datetime.date(2026, 3, 9)  # Monday of ISO week 11
WEEK_END = datetime.date(2026, 3, 15)


class TestShareDemandService(TapirIntegrationTest):
    @classmethod
    def setUpTestData(cls):
        ParameterDefinitions().import_definitions(bulk_create=True)

    def setUp(self):
        super().setUp()
        self._set_parameter(ParameterKeys.FARMING_SAFETY_MARGIN_PERCENT, 0)
        self._set_parameter(ParameterKeys.FARMING_EXPECTED_JOKER_PERCENT, 0)
        self._set_parameter(ParameterKeys.JOKERS_ENABLED, True)

        self.period = GrowingPeriodFactory.create(
            start_date=datetime.date(2026, 1, 1), end_date=datetime.date(2026, 12, 31)
        )
        self.product_type = ProductTypeFactory.create(delivery_cycle=WEEKLY[0])
        self.product = ProductFactory.create(type=self.product_type)
        ProductPriceFactory.create(
            product=self.product, size=1, valid_from=datetime.date(2026, 1, 1)
        )
        self.crop = CropFactory.create(name="Möhre")
        ShareContent.objects.create(
            product=self.product,
            crop=self.crop,
            valid_from=datetime.date(2026, 1, 1),
            valid_to=datetime.date(2026, 12, 31),
            quantity_per_share=Decimal("0.5"),
        )
        self.location_a = PickupLocationFactory.create(name="Hof")
        self.location_b = PickupLocationFactory.create(name="Lemgo")
        self.member_a = self._create_member(self.location_a, quantity=2)
        self.member_b = self._create_member(self.location_b, quantity=1)

    def _create_member(self, location, quantity):
        member = MemberFactory.create()
        MemberPickupLocationFactory.create(
            member=member,
            pickup_location=location,
            valid_from=datetime.date(2025, 1, 1),
        )
        SubscriptionFactory.create(
            member=member, product=self.product, period=self.period, quantity=quantity
        )
        return member

    def _demand(self, **kwargs):
        entries = ShareDemandService.get_demand(
            start_date=WEEK_START, end_date=WEEK_END, cache={}, **kwargs
        )
        return {entry.pickup_location_id: entry.quantity for entry in entries}

    def test_getDemand_default_quantityTimesContentPerLocation(self):
        entries = ShareDemandService.get_demand(WEEK_START, WEEK_END, cache={})

        self.assertEqual({(2026, 11)}, {(e.year, e.week) for e in entries})
        self.assertEqual({self.crop.id}, {e.crop_id for e in entries})
        self.assertEqual(
            {
                self.location_a.id: Decimal("1.000"),
                self.location_b.id: Decimal("0.500"),
            },
            self._demand(),
        )

    def test_getDemand_memberHasJoker_memberNotCounted(self):
        Joker.objects.create(member=self.member_a, date=datetime.date(2026, 3, 11))

        self.assertEqual({self.location_b.id: Decimal("0.500")}, self._demand())

    def test_getDemand_productTypeNotAffectedByJokers_jokerIgnored(self):
        self.product_type.is_affected_by_jokers = False
        self.product_type.save()
        Joker.objects.create(member=self.member_a, date=datetime.date(2026, 3, 11))

        self.assertEqual(Decimal("1.000"), self._demand()[self.location_a.id])

    def test_getDemand_weekWithoutDelivery_noDemand(self):
        self.period.weeks_without_delivery = [11]
        self.period.save()

        self.assertEqual({}, self._demand())

    def test_getDemand_shareContentNotValidInWeek_noDemand(self):
        ShareContent.objects.update(valid_from=datetime.date(2026, 4, 1))

        self.assertEqual({}, self._demand())

    def test_getDemand_safetyMargin_isAdded(self):
        self._set_parameter(ParameterKeys.FARMING_SAFETY_MARGIN_PERCENT, 10)

        self.assertEqual(Decimal("1.100"), self._demand()[self.location_a.id])

    def test_getDemand_expectedJokersAndNoJokerKnown_reducesDemand(self):
        self._set_parameter(ParameterKeys.FARMING_EXPECTED_JOKER_PERCENT, 20)

        self.assertEqual(Decimal("0.800"), self._demand()[self.location_a.id])

    def test_getDemand_expectedJokersButJokersKnown_onlyRealJokersCount(self):
        self._set_parameter(ParameterKeys.FARMING_EXPECTED_JOKER_PERCENT, 20)
        Joker.objects.create(member=self.member_b, date=datetime.date(2026, 3, 10))

        self.assertEqual({self.location_a.id: Decimal("1.000")}, self._demand())

    def test_getDemand_filteredByPickupLocation_onlyThatLocation(self):
        self.assertEqual(
            {self.location_b.id: Decimal("0.500")},
            self._demand(pickup_location_id=self.location_b.id),
        )

    def test_getDemand_capacityBasis_scaledToPlannedShares(self):
        # 3 shares of size 1 are subscribed, 6 are planned: demand doubles.
        ProductCapacityFactory.create(
            period=self.period, product_type=self.product_type, capacity=6
        )

        self.assertEqual(
            {
                self.location_a.id: Decimal("2.000"),
                self.location_b.id: Decimal("1.000"),
            },
            self._demand(planning_basis=FARMING_PLANNING_BASIS_CAPACITY),
        )

    def test_getDemand_subscriptionBasis_capacityIgnored(self):
        ProductCapacityFactory.create(
            period=self.period, product_type=self.product_type, capacity=6
        )

        self.assertEqual(
            Decimal("1.000"),
            self._demand(planning_basis=FARMING_PLANNING_BASIS_SUBSCRIPTIONS)[
                self.location_a.id
            ],
        )

    def test_getDemand_severalWeeks_oneEntryPerWeek(self):
        entries = ShareDemandService.get_demand(
            WEEK_START, WEEK_START + datetime.timedelta(days=20), cache={}
        )

        self.assertEqual([11, 12, 13], sorted({entry.week for entry in entries}))
