from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST


@require_GET
@ensure_csrf_cookie
def registration_page(request):
    return HttpResponse(status=501)


@require_GET
def login_page(request):
    return HttpResponse(status=501)


@require_POST
def register(request):
    return HttpResponse(status=501)


def csrf_failure(request, reason=""):
    return JsonResponse({"error": {"code": "csrf_failed", "message": "Запрос отклонён"}}, status=403)
