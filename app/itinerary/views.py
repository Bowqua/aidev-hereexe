from uuid import UUID
from zoneinfo import available_timezones

from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from config.api import (
    api_error,
    bad_request,
    execute_idempotent_write,
    json_object,
    parse_viewer_tz,
    protected_endpoint,
)
from itinerary.services import PlaceValidationError, create_place, preview_place
from itinerary.timezone_utils import TimeAmbiguousError, TimeGapError
from trips.models import Trip
from users.access import AuthenticationRequired, TripNotFound, require_actor, require_owned_trip


def _parse_uuid(raw_id: str) -> UUID | None:
    try:
        return UUID(raw_id)
    except (ValueError, TypeError):
        return None


def _handle_time_or_validation_error(exc: Exception):
    if isinstance(exc, PlaceValidationError):
        return api_error(422, "validation", "Проверьте заполнение полей", fields=exc.fields)
    if isinstance(exc, TimeGapError):
        return api_error(
            422,
            "time_gap",
            "Такого местного времени не существует",
            fields={exc.field: "Такого местного времени не существует"},
        )
    if isinstance(exc, TimeAmbiguousError):
        return api_error(
            422,
            "time_ambiguous",
            "Выберите вариант местного времени",
            options={exc.field: exc.options},
        )
    raise exc


@require_GET
@never_cache
def place_create_page(request, trip_id):
    try:
        actor_id = require_actor(request)
    except AuthenticationRequired:
        return redirect("login-page")

    parsed_trip = _parse_uuid(trip_id)
    if parsed_trip is None:
        raise Http404("Поездка не найдена")

    try:
        require_owned_trip(actor_id, parsed_trip)
    except TripNotFound as exc:
        raise Http404("Поездка не найдена") from exc

    trip = Trip.objects.get(pk=parsed_trip)
    timezones = sorted(tz for tz in available_timezones() if "/" in tz and not tz.startswith("Etc/"))
    return render(
        request,
        "itinerary/place_form.html",
        {
            "page_title": "Добавить место",
            "mode": "create",
            "trip": trip,
            "timezones": timezones,
            "default_tz": "Europe/London",
            "cancel_url": f"/trips/{trip.pk}/",
            "submit_url": f"/api/v1/trips/{trip.pk}/places",
            "submit_method": "POST",
            "preview_url": f"/api/v1/trips/{trip.pk}/places/preview",
        },
    )


@protected_endpoint(["POST"])
def place_preview_api(request, actor_id, trip_id):
    parsed_trip = _parse_uuid(trip_id)
    if parsed_trip is None:
        return api_error(404, "trip_not_found", "Поездка не найдена")

    viewer_tz = parse_viewer_tz(request)
    if viewer_tz is None:
        return api_error(422, "invalid_timezone", "Некорректный часовой пояс")

    data = json_object(request)
    if data is None:
        return bad_request()

    place_id = None
    if "placeId" in data and data["placeId"] is not None:
        place_id = _parse_uuid(str(data["placeId"]))

    try:
        result = preview_place(actor_id, parsed_trip, viewer_tz, data, place_id=place_id)
    except TripNotFound:
        return api_error(404, "trip_not_found", "Поездка не найдена")
    except (PlaceValidationError, TimeGapError, TimeAmbiguousError) as exc:
        return _handle_time_or_validation_error(exc)


@require_GET
@never_cache
def place_edit_page(request, trip_id, place_id):
    return JsonResponse({"error": {"code": "not_implemented", "message": "Not implemented"}}, status=501)


@protected_endpoint(["PATCH", "DELETE"])
def place_item_api(request, actor_id, trip_id, place_id):
    return JsonResponse({"error": {"code": "not_implemented", "message": "Not implemented"}}, status=501)


@protected_endpoint(["POST"])
def place_move_api(request, actor_id, trip_id, place_id):
    return JsonResponse({"error": {"code": "not_implemented", "message": "Not implemented"}}, status=501)
    return JsonResponse(result, status=200)


@protected_endpoint(["POST"])
def places_collection_api(request, actor_id, trip_id):
    parsed_trip = _parse_uuid(trip_id)
    if parsed_trip is None:
        return api_error(404, "trip_not_found", "Поездка не найдена")

    data = json_object(request)
    if data is None:
        return bad_request()

    try:
        return execute_idempotent_write(
            request,
            actor_id,
            lambda: (201, create_place(actor_id, parsed_trip, data)),
        )
    except TripNotFound:
        return api_error(404, "trip_not_found", "Поездка не найдена")
    except (PlaceValidationError, TimeGapError, TimeAmbiguousError) as exc:
        return _handle_time_or_validation_error(exc)


@require_GET
@never_cache
def place_edit_page(request, trip_id, place_id):
    return JsonResponse({"error": {"code": "not_implemented", "message": "Not implemented"}}, status=501)


@protected_endpoint(["PATCH", "DELETE"])
def place_item_api(request, actor_id, trip_id, place_id):
    return JsonResponse({"error": {"code": "not_implemented", "message": "Not implemented"}}, status=501)


@protected_endpoint(["POST"])
def place_move_api(request, actor_id, trip_id, place_id):
    return JsonResponse({"error": {"code": "not_implemented", "message": "Not implemented"}}, status=501)
