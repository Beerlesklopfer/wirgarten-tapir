import datetime
from collections import defaultdict
from decimal import Decimal

import numpy as np

from tapir.bakery.services.bread_delivery_context_service import (
    BreadDeliveryContextService,
)
from tapir.configuration.parameter import get_parameter_value
from tapir.deliveries.models import Joker
from tapir.deliveries.services.delivery_date_calculator import DeliveryDateCalculator
from tapir.deliveries.services.joker_management_service import JokerManagementService
from tapir.deliveries.services.pick_list_builder import PickListBuilder
from tapir.farming.models import ShareContent
from tapir.farming.services.demand_tensor import (
    DeliveryWeek,
    DemandEntry,
    DemandTensor,
)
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


class ShareDemandService:
    """How much of each crop the shares need, per delivery week and pickup location.

    Follows the pick lists: active subscriptions plus automatic renewals, the
    member's pickup location at the delivery date, delivery cycles, weeks without
    delivery, jokers and donations. Multiplied by the share contents and, as
    configured, scaled to the planned capacity and increased by a safety margin.

    The calculation is a tensor contraction over weeks w, pickup locations l,
    products p and crops c:

        demand[w, l, c] = sum_p shares[w, l, p] * capacity[w, p] * content[w, p, c] * week[w]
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
        tensor = cls.get_demand_tensor(start_date, end_date, cache, planning_basis)
        if pickup_location_id is not None:
            tensor = tensor.for_location(pickup_location_id)
        return tensor.to_entries()

    @classmethod
    def get_demand_tensor(
        cls,
        start_date: datetime.date,
        end_date: datetime.date,
        cache: dict,
        planning_basis: str | None = None,
    ) -> DemandTensor:
        if planning_basis is None:
            planning_basis = get_parameter_value(
                ParameterKeys.FARMING_PLANNING_BASIS, cache=cache
            )
        weeks = cls.get_delivery_weeks(start_date, end_date, cache)
        contents = cls.get_share_contents(start_date, end_date, weeks)
        product_ids = sorted({content.product_id for content in contents})
        crop_ids = sorted({content.crop_id for content in contents})

        content_matrix = cls.build_content_matrix(
            weeks, product_ids, crop_ids, contents
        )
        shares_by_week = [
            cls.get_delivered_shares(
                delivery_week,
                {product_ids[p] for p in np.nonzero(content_matrix[w].any(axis=1))[0]},
                cache,
            )
            for w, delivery_week in enumerate(weeks)
        ]
        location_ids = sorted(
            {location_id for shares in shares_by_week for (location_id, _) in shares}
        )
        share_matrix = cls.build_share_matrix(shares_by_week, location_ids, product_ids)
        if planning_basis == FARMING_PLANNING_BASIS_CAPACITY:
            capacity_matrix = cls.build_capacity_matrix(
                weeks, product_ids, contents, share_matrix, cache
            )
        else:
            capacity_matrix = np.ones((len(weeks), len(product_ids)))
        week_factors = cls.build_week_factors(weeks, cache)

        values = np.einsum(
            "wlp,wp,wpc,w->wlc",
            share_matrix,
            capacity_matrix,
            content_matrix,
            week_factors,
        )
        return DemandTensor(
            weeks=weeks, location_ids=location_ids, crop_ids=crop_ids, values=values
        )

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
    def get_share_contents(
        cls,
        start_date: datetime.date,
        end_date: datetime.date,
        weeks: list[DeliveryWeek],
    ) -> list[ShareContent]:
        if not weeks:
            return []
        first = min(start_date, weeks[0].delivery_date)
        last = max(end_date, weeks[-1].delivery_date)
        return list(
            ShareContent.objects.filter(
                valid_from__lte=last, valid_to__gte=first
            ).select_related("product")
        )

    @classmethod
    def build_content_matrix(
        cls,
        weeks: list[DeliveryWeek],
        product_ids: list[str],
        crop_ids: list[str],
        contents: list[ShareContent],
    ) -> np.ndarray:
        """content[w, p, c]: quantity of crop c in one share of product p in week w."""
        matrix = np.zeros((len(weeks), len(product_ids), len(crop_ids)))
        product_index = {product_id: i for i, product_id in enumerate(product_ids)}
        crop_index = {crop_id: i for i, crop_id in enumerate(crop_ids)}
        for w, delivery_week in enumerate(weeks):
            for content in contents:
                if (
                    content.valid_from
                    <= delivery_week.delivery_date
                    <= content.valid_to
                ):
                    matrix[
                        w,
                        product_index[content.product_id],
                        crop_index[content.crop_id],
                    ] += float(content.quantity_per_share)
        return matrix

    @classmethod
    def get_delivered_shares(
        cls, delivery_week: DeliveryWeek, product_ids: set[str], cache: dict
    ) -> dict[tuple[str, str], int]:
        """Number of delivered shares keyed by (pickup location id, product id)."""
        if not product_ids:
            return {}
        shares: dict[tuple[str, str], int] = defaultdict(int)
        delivery_date = delivery_week.delivery_date
        for subscription in cls.get_delivered_subscriptions(
            delivery_date, product_ids, cache
        ):
            location_id = cls.get_pickup_location_id(subscription, delivery_date, cache)
            if location_id is not None:
                shares[(location_id, subscription.product_id)] += subscription.quantity
        return shares

    @classmethod
    def build_share_matrix(
        cls,
        shares_by_week: list[dict[tuple[str, str], int]],
        location_ids: list[str],
        product_ids: list[str],
    ) -> np.ndarray:
        """shares[w, l, p]: delivered shares of product p at pickup location l in week w."""
        matrix = np.zeros((len(shares_by_week), len(location_ids), len(product_ids)))
        location_index = {location_id: i for i, location_id in enumerate(location_ids)}
        product_index = {product_id: i for i, product_id in enumerate(product_ids)}
        for w, shares in enumerate(shares_by_week):
            for (location_id, product_id), quantity in shares.items():
                matrix[w, location_index[location_id], product_index[product_id]] = (
                    quantity
                )
        return matrix

    @classmethod
    def build_capacity_matrix(
        cls,
        weeks: list[DeliveryWeek],
        product_ids: list[str],
        contents: list[ShareContent],
        share_matrix: np.ndarray,
        cache: dict,
    ) -> np.ndarray:
        """capacity[w, p]: factor from today's subscriptions to the planned capacity."""
        type_by_product = {
            content.product_id: content.product.type_id for content in contents
        }
        matrix = np.ones((len(weeks), len(product_ids)))
        for w, delivery_week in enumerate(weeks):
            delivered = np.nonzero(share_matrix[w].any(axis=0))[0]
            type_ids = {type_by_product[product_ids[p]] for p in delivered}
            factors = cls.get_capacity_factors(type_ids, delivery_week, cache)
            for p in delivered:
                matrix[w, p] = float(factors[type_by_product[product_ids[p]]])
        return matrix

    @classmethod
    def build_week_factors(cls, weeks: list[DeliveryWeek], cache: dict) -> np.ndarray:
        """week[w]: safety margin, and the expected jokers while none are known yet."""
        safety_factor = 1 + float(
            get_parameter_value(
                ParameterKeys.FARMING_SAFETY_MARGIN_PERCENT, cache=cache
            )
        ) / float(HUNDRED)
        expected_joker_factor = 1 - float(
            get_parameter_value(
                ParameterKeys.FARMING_EXPECTED_JOKER_PERCENT, cache=cache
            )
        ) / float(HUNDRED)
        return np.array(
            [
                safety_factor
                * (
                    1
                    if cls.are_jokers_known_for_week(delivery_week)
                    else expected_joker_factor
                )
                for delivery_week in weeks
            ]
        )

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
