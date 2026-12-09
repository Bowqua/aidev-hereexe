from django.http import JsonResponse

from config.api import protected_endpoint


@protected_endpoint(["POST"])
def trips_collection(request, actor_id):
    return JsonResponse({"error": {"code": "not_implemented", "message": "Not implemented"}}, status=501)


def trip_create_page(request):
    return JsonResponse({"error": {"code": "not_implemented", "message": "Not implemented"}}, status=501)
