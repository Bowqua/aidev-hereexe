from uuid import UUID

from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from config.api import (
    api_error,
    bad_request,
    execute_idempotent_write,
    json_object,
    protected_endpoint,
)
from finance.services import set_trip_budget
from trips.models import Trip
from trips.services import TripValidationError
from users.access import AuthenticationRequired, TripNotFound, require_actor, require_owned_trip


def _parse_uuid(raw_id: str) -> UUID | None:
    try:
        return UUID(raw_id)
    except (ValueError, TypeError):
        return None


def _format_rubles_input(kop: int | None) -> str:
    if kop is None:
        return ""
    whole, frac = divmod(kop, 100)
    return f"{whole},{frac:02d}"


@require_GET
@never_cache
def trip_budget_page(request, trip_id):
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
    return render(
        request,
        "finance/budget_form.html",
        {
            "trip": trip,
            "budget_rub": _format_rubles_input(trip.budget_kop_int),
            "spent_kop": "0",
            "cancel_url": f"/trips/{trip.pk}/",
            "submit_url": f"/api/v1/trips/{trip.pk}/budget",
        },
    )


@protected_endpoint(["PUT"])
def trip_budget_api(request, actor_id, trip_id):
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
            lambda: (200, set_trip_budget(actor_id, parsed_trip, data)),
        )
    except TripNotFound:
        return api_error(404, "trip_not_found", "Поездка не найдена")
    except TripValidationError as exc:
        return api_error(422, "validation", "Проверьте заполнение полей", fields=exc.fields)


@require_GET
@never_cache
def expense_create_page(request, trip_id):
    from django.http import JsonResponse

    return JsonResponse({"error": {"code": "not_implemented", "message": "Not implemented"}}, status=501)


@require_GET
@never_cache
def expense_edit_page(request, trip_id, expense_id):
    from django.http import JsonResponse

    return JsonResponse({"error": {"code": "not_implemented", "message": "Not implemented"}}, status=501)


@protected_endpoint(["POST"])
def expenses_collection_api(request, actor_id, trip_id):
    from django.http import JsonResponse

    return JsonResponse({"error": {"code": "not_implemented", "message": "Not implemented"}}, status=501)


@protected_endpoint(["PATCH", "DELETE"])
def expense_item_api(request, actor_id, trip_id, expense_id):
    from django.http import JsonResponse

    return JsonResponse({"error": {"code": "not_implemented", "message": "Not implemented"}}, status=501)
