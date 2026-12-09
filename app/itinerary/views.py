from django.http import JsonResponse

from config.api import protected_endpoint


def place_create_page(request, trip_id):
    return JsonResponse({"error": {"code": "not_implemented", "message": "Not implemented"}}, status=501)


@protected_endpoint(["POST"])
def place_preview_api(request, actor_id, trip_id):
    return JsonResponse({"error": {"code": "not_implemented", "message": "Not implemented"}}, status=501)


@protected_endpoint(["POST"])
def places_collection_api(request, actor_id, trip_id):
    return JsonResponse({"error": {"code": "not_implemented", "message": "Not implemented"}}, status=501)
