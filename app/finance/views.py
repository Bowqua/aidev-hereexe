from django.http import JsonResponse

from config.api import protected_endpoint


def trip_budget_page(request, trip_id):
    return JsonResponse({"error": {"code": "not_implemented", "message": "Not implemented"}}, status=501)


@protected_endpoint(["PUT"])
def trip_budget_api(request, actor_id, trip_id):
    return JsonResponse({"error": {"code": "not_implemented", "message": "Not implemented"}}, status=501)
