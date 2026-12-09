from django.http import JsonResponse

from config.api import protected_endpoint


@protected_endpoint(["GET"])
def trips_list_api(request, actor_id):
    return JsonResponse({"error": {"code": "not_implemented", "message": "Not implemented"}}, status=501)


@protected_endpoint(["GET"])
def trip_detail_api(request, actor_id, trip_id):
    return JsonResponse({"error": {"code": "not_implemented", "message": "Not implemented"}}, status=501)


def trip_detail_page(request, trip_id):
    return JsonResponse({"error": {"code": "not_implemented", "message": "Not implemented"}}, status=501)
