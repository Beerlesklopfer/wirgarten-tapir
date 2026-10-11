# STUB BEGIN [M2/AP2.2] Plantings (Sätze) as a linear distribution model.
import numpy as np

from tapir.farming.services.demand_tensor import DemandTensor


class PlantingScheduler:
    """Distributes the demand of a crop over candidate plantings.

    The yield is scalar in the sown amount: planting k with amount x_k >= 0
    delivers x_k * a_k[w], where the harvest profile a_k[w] is the yield per
    sown unit (yield per plant * germination * (1 - loss)) spread over the
    harvest weeks. Dates run backwards: harvest start -> planting date
    (-days_to_harvest) -> sowing date (-days_in_nursery).

    Coverage: A @ x >= D_c with A[w, k] = a_k[w] and D_c = demand.per_crop()[:, c].
    Solved as a linear programme (OR-Tools GLOP) that minimises surplus plus a
    penalty for shortfall; without ortools one planting per harvest window.
    """

    @classmethod
    def build_profile_matrix(cls, crop, candidate_sowing_dates, weeks) -> np.ndarray:
        raise NotImplementedError(
            "PlantingScheduler.build_profile_matrix folgt in M2/AP2.2"
        )

    @classmethod
    def distribute(cls, crop, demand: DemandTensor, candidate_sowing_dates):
        raise NotImplementedError("PlantingScheduler.distribute folgt in M2/AP2.2")


# STUB END [M2/AP2.2]
