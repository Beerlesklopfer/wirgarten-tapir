import datetime
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal

from tapir.bakery.services.bread_delivery_context_service import (
    BreadDeliveryContextService,
)
from tapir.configuration.parameter import get_parameter_value
from tapir.deliveries.models import Joker
from tapir.deliveries.services.delivery_date_calculator import DeliveryDateCalculator
from tapir.deliveries.services.joker_management_service import JokerManagementService
from tapir.deliveries.services.pick_list_builder import PickListBuilder
from tapir.farming.models import ShareContent
from tapir.subscriptions.services.automatic_subscription_renewal_service import (
    AutomaticSubscriptionRenewalService,
)
from tapir.utils.services.tapir_cache import TapirCache
from tapir.wirgarten.models import Subscription
from tapir.wirgarten.parameter_definitions.parameter_definitions_farming import (
    FARMING_PLANNING_BASIS_CAPACITY,
)
from tapir.wirgarten.parameter_keys import ParameterKeys
from tapir.wirgarten.service.products import get_product_price

HUNDRED = Decimal(100)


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


class ShareDemandService:
    """How much of each crop the shares need, per delivery week and pickup location.

    Follows the pick lists: active subscriptions plus automatic renewals, the
    member's pickup location at the delivery date, delivery cycles, weeks without
    delivery, jokers and donations. Multiplied by the share contents and, as
    configured, scaled to the planned capacity and increased by a safety margin.
    """

    @classmethod
    def get_demand(
        cls,
        start_date: datetime.date,
        end_date: datetime.date,
        cache: dict,
        pickup_location_id: str | None = None,
        planning_basis: str | None = None,
    ) -> list[DemandEntry]:
        if planning_basis is None:
            planning_basis = get_parameter_value(
                ParameterKeys.FARMING_PLANNING_BASIS, cache=cache
            )
        safety_factor = (
            1
            + Decimal(
                get_parameter_value(
                    ParameterKeys.FARMING_SAFETY_MARGIN_PERCENT, cache=cache
                )
            )
            / HUNDRED
        )
        expected_joker_factor = (
            1
            - Decimal(
                get_parameter_value(
                    ParameterKeys.FARMING_EXPECTED_JOKER_PERCENT, cache=cache
                )
            )
            / HUNDRED
        )

        entries = []
        for delivery_week in cls.get_delivery_weeks(start_date, end_date, cache):
            by_type = cls.get_raw_demand_by_type(delivery_week, cache)
            if planning_basis == FARMING_PLANNING_BASIS_CAPACITY:
                factors = cls.get_capacity_factors(
                    {type_id for (_, type_id) in by_type}, delivery_week, cache
                )
            else:
                factors = {}
            quantities: dict[tuple[str, str], Decimal] = defaultdict(Decimal)
            for (key, type_id), quantity in by_type.items():
                quantities[key] += quantity * factors.get(type_id, Decimal(1))

            week_factor = safety_factor
            if not cls.are_jokers_known_for_week(delivery_week):
                week_factor *= expected_joker_factor

            for (location_id, crop_id), quantity in sorted(quantities.items()):
                if pickup_location_id is not None and location_id != pickup_location_id:
                    continue
                entries.append(
                    DemandEntry(
                        year=delivery_week.year,
                        week=delivery_week.week,
                        delivery_date=delivery_week.delivery_date,
                        pickup_location_id=location_id,
                        crop_id=crop_id,
                        quantity=(quantity * week_factor).quantize(Decimal("0.001")),
                    )
                )
        return entries

    @classmethod
    def get_delivery_weeks(
        cls, start_date: datetime.date, end_date: datetime.date, cache: dict
    ) -> list[DeliveryWeek]:
        monday = start_date - datetime.timedelta(days=start_date.weekday())
        weeks = []
        while monday <= end_date:
            year, week, _ = monday.isocalendar()
            weeks.append(
                DeliveryWeek(
                    year=year,
                    week=week,
                    delivery_date=BreadDeliveryContextService.get_reference_date(
                        year, week, cache
                    ),
                )
            )
            monday += datetime.timedelta(days=7)
        return weeks

    @classmethod
    def get_raw_demand_by_type(
        cls, delivery_week: DeliveryWeek, cache: dict
    ) -> dict[tuple[tuple[str, str], str], Decimal]:
        """Demand keyed by ((pickup location id, crop id), product type id), before any factor."""
        delivery_date = delivery_week.delivery_date
        contents_by_product = cls.get_share_contents_by_product(delivery_date)
        if not contents_by_product:
            return {}

        result: dict[tuple[tuple[str, str], str], Decimal] = defaultdict(Decimal)
        for subscription in cls.get_delivered_subscriptions(
            delivery_date, set(contents_by_product), cache
        ):
            location_id = cls.get_pickup_location_id(subscription, delivery_date, cache)
            if location_id is None:
                continue
            for content in contents_by_product[subscription.product_id]:
                result[
                    ((location_id, content.crop_id), subscription.product.type_id)
                ] += (subscription.quantity * content.quantity_per_share)
        return result

    @classmethod
    def get_share_contents_by_product(
        cls, delivery_date: datetime.date
    ) -> dict[str, list[ShareContent]]:
        contents = defaultdict(list)
        for content in ShareContent.objects.filter(
            valid_from__lte=delivery_date, valid_to__gte=delivery_date
        ):
            contents[content.product_id].append(content)
        return contents

    @classmethod
    def get_delivered_subscriptions(
        cls, delivery_date: datetime.date, product_ids: set[str], cache: dict
    ) -> list[Subscription]:
        subscriptions = (
            AutomaticSubscriptionRenewalService.get_subscriptions_and_renewals(
                reference_date=delivery_date,
                subscription_filter=lambda subscription: subscription.product_id
                in product_ids,
                cache=cache,
            )
        )
        jokers_enabled = get_parameter_value(ParameterKeys.JOKERS_ENABLED, cache=cache)

        delivered = []
        for subscription in subscriptions:
            product_type = subscription.product.type
            if not DeliveryDateCalculator.is_week_delivered(
                product_type=product_type,
                delivery_date=delivery_date,
                check_for_weeks_without_delivery=True,
                cache=cache,
            ):
                continue
            if (
                jokers_enabled
                and product_type.is_affected_by_jokers
                and JokerManagementService.does_member_have_a_joker_in_week(
                    member=subscription.member,
                    reference_date=delivery_date,
                    cache=cache,
                )
            ):
                continue
            delivered.append(subscription)
        return delivered

    @classmethod
    def get_pickup_location_id(
        cls, subscription: Subscription, delivery_date: datetime.date, cache: dict
    ) -> str | None:
        # Donated deliveries still need the vegetables, at the forwarding location.
        pickup_location = PickListBuilder.get_member_pickup_location_for_pick_list(
            member=subscription.member,
            reference_date=delivery_date,
            cache=cache,
            product_type_is_affected_by_jokers=subscription.product.type.is_affected_by_jokers,
        )
        return None if pickup_location is None else pickup_location.id

    @classmethod
    def are_jokers_known_for_week(cls, delivery_week: DeliveryWeek) -> bool:
        monday = delivery_week.delivery_date - datetime.timedelta(
            days=delivery_week.delivery_date.weekday()
        )
        return Joker.objects.filter(
            date__gte=monday, date__lt=monday + datetime.timedelta(days=7)
        ).exists()

    @classmethod
    def get_capacity_factors(
        cls, product_type_ids: set[str], delivery_week: DeliveryWeek, cache: dict
    ) -> dict[str, Decimal]:
        """Planned capacity / size of today's subscriptions, per product type.

        The mix of products and pickup locations stays as it is, only the total
        follows ProductCapacity, e.g. to plan before the bidding round.
        """
        delivery_date = delivery_week.delivery_date
        factors = {}
        for product_type_id in product_type_ids:
            product_type = TapirCache.get_product_type_by_id(
                cache=cache, product_type_id=product_type_id
            )
            capacity = TapirCache.get_product_type_capacity_at_date(
                cache=cache, product_type=product_type, reference_date=delivery_date
            )
            used = cls.get_used_size(product_type_id, delivery_date, cache)
            factors[product_type_id] = (
                Decimal(1)
                if capacity is None or not used
                else Decimal(capacity.capacity) / used
            )
        return factors

    @classmethod
    def get_used_size(
        cls, product_type_id: str, delivery_date: datetime.date, cache: dict
    ) -> Decimal:
        used = Decimal(0)
        for (
            subscription
        ) in AutomaticSubscriptionRenewalService.get_subscriptions_and_renewals(
            reference_date=delivery_date,
            subscription_filter=lambda subscription: subscription.product.type_id
            == product_type_id,
            cache=cache,
        ):
            price = get_product_price(
                subscription.product_id, reference_date=delivery_date, cache=cache
            )
            if price is not None:
                used += Decimal(subscription.quantity) * Decimal(price.size)
        return used
