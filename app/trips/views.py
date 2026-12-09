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
from trips.services import TripValidationError, create_trip
from users.access import AuthenticationRequired, require_actor


@require_GET
@never_cache
def trip_create_page(request):
    try:
        require_actor(request)
    except AuthenticationRequired:
        return redirect("login-page")
    return render(
        request,
        "trips/trip_form.html",
        {
            "page_title": "Новая поездка",
            "mode": "create",
            "cancel_url": "/trips/",
            "submit_url": "/api/v1/trips",
            "submit_method": "POST",
        },
    )


@require_GET
@never_cache
def trip_edit_page(request, trip_id):
    from django.http import JsonResponse

    return JsonResponse({"error": {"code": "not_implemented", "message": "Not implemented"}}, status=501)


@protected_endpoint(["GET"])
def trip_period_warnings(request, actor_id, trip_id):
    from django.http import JsonResponse

    return JsonResponse({"error": {"code": "not_implemented", "message": "Not implemented"}}, status=501)


@protected_endpoint(["PATCH", "DELETE"])
def trip_item_api(request, actor_id, trip_id):
    from django.http import JsonResponse

    return JsonResponse({"error": {"code": "not_implemented", "message": "Not implemented"}}, status=501)


@protected_endpoint(["GET", "POST"])
def trips_collection(request, actor_id):
    if request.method == "GET":
        from viewer.views import handle_trips_list

        return handle_trips_list(request, actor_id)

    data = json_object(request)
    if data is None:
        return bad_request()

    try:
        return execute_idempotent_write(
            request,
            actor_id,
            lambda: (201, create_trip(actor_id, data)),
        )
    except TripValidationError as exc:
        return api_error(
            422,
            "validation",
            "Проверьте заполнение полей",
            fields=exc.fields,
        )
