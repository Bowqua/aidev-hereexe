from uuid import UUID

from trips.models import Trip
from trips.services import TripValidationError, parse_budget_kop
from users.access import require_owned_trip


def set_trip_budget(actor_id: UUID, trip_id: UUID, payload: dict) -> UUID:
    ref = require_owned_trip(actor_id, trip_id, for_write=True)
    if "budgetKop" not in payload:
        raise TripValidationError(
            {"budgetKop": "Бюджет должен быть неотрицательным числом с точностью до копейки"}
        )
    try:
        budget_kop = parse_budget_kop(payload["budgetKop"])
    except (ValueError, TypeError) as exc:
        raise TripValidationError(
            {"budgetKop": "Бюджет должен быть неотрицательным числом с точностью до копейки"}
        ) from exc

    Trip.objects.filter(pk=ref.id).update(budget_kop=budget_kop)
    return ref.id
