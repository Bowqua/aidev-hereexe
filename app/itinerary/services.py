from uuid import UUID
from zoneinfo import ZoneInfo


def ordered_places(trip_ref, viewer_tz: ZoneInfo) -> list[dict]:
    raise NotImplementedError


def period_warnings(trip_ref, start_date, end_date) -> list[dict]:
    raise NotImplementedError


def preview_place(actor_id: UUID, trip_id: UUID, viewer_tz: ZoneInfo, payload: dict, place_id: UUID | None = None) -> dict:
    raise NotImplementedError


def create_place(actor_id: UUID, trip_id: UUID, payload: dict) -> UUID:
    raise NotImplementedError
