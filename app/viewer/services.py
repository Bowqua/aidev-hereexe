from uuid import UUID
from zoneinfo import ZoneInfo


def list_trips(actor_id: UUID, viewer_tz: ZoneInfo) -> list[dict]:
    raise NotImplementedError


def trip_detail(actor_id: UUID, trip_id: UUID, viewer_tz: ZoneInfo) -> dict:
    raise NotImplementedError
