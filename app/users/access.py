from uuid import UUID

from django.db.models import QuerySet
from django.http import HttpRequest


class AuthenticationRequired(Exception):
    pass


def require_actor(request: HttpRequest) -> UUID:
    if not request.user.is_authenticated:
        raise AuthenticationRequired
    return request.user.pk


def owned_trip_queryset(queryset: QuerySet, actor_id: UUID, trip_id: UUID) -> QuerySet:
    return queryset.filter(pk=trip_id, owner_id=actor_id)


class TripNotFound(Exception):
    pass


def require_owned_trip(actor_id: UUID, trip_id: UUID, for_write: bool = False):
    raise NotImplementedError
