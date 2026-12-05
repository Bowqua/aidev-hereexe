import json

from django.db import IntegrityError, transaction
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET, require_POST
from psycopg.errors import UniqueViolation

from .credentials import EMAIL_TAKEN, normalize_email, registration_errors
from .models import User


def api_error(status, code, message, fields=None):
    error = {"code": code, "message": message}
    if fields:
        error["fields"] = fields
    return JsonResponse({"error": error}, status=status)


def reject_non_json_constant(value):
    raise ValueError(f"{value} is not a JSON constant")


def json_object(request):
    try:
        data = json.loads(request.body.decode("utf-8"), parse_constant=reject_non_json_constant)
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def bad_request():
    return api_error(400, "bad_request", "Некорректный запрос")


@require_GET
def registration_page(request):
    return render(request, "users/registration.html")


@require_GET
def login_page(request):
    return render(request, "users/login.html")


@require_POST
def register(request):
    data = json_object(request)
    if data is None:
        return bad_request()

    raw_email = data.get("email")
    email = normalize_email(raw_email) if isinstance(raw_email, str) else ""
    password = data.get("password")
    fields = registration_errors(email, password)
    if fields:
        if "email" in fields:
            return api_error(422, "invalid_email", fields["email"], fields)
        return api_error(422, "password_too_short", fields["password"], fields)

    try:
        with transaction.atomic():
            user = User.objects.create_user(email, password)
    except IntegrityError as error:
        if not isinstance(error.__cause__, UniqueViolation) or not User.objects.filter(email=email).exists():
            raise
        return api_error(422, "email_taken", EMAIL_TAKEN, {"email": EMAIL_TAKEN})
    return JsonResponse({"id": user.pk}, status=201)


def csrf_failure(request, reason=""):
    return api_error(403, "csrf_failed", "Запрос отклонён")


@require_GET
def index(request):
    return HttpResponse(status=501)


@require_GET
def trips_page(request):
    return HttpResponse(status=501)


@require_POST
def login(request):
    return HttpResponse(status=501)
