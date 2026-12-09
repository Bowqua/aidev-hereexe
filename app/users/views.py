import json

from django.contrib.auth import authenticate, login as start_session, logout as end_session
from django.db import IntegrityError, transaction
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt, csrf_protect
from django.views.decorators.http import require_GET, require_POST
from psycopg.errors import UniqueViolation

from .access import AuthenticationRequired, require_actor
from .credentials import EMAIL_TAKEN, normalize_email, registration_errors, valid_email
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
        if not isinstance(data, dict):
            return None
        # JSON escapes can introduce unpaired surrogates after UTF-8 decoding.
        json.dumps(data, ensure_ascii=False).encode("utf-8")
    except (ValueError, RecursionError):
        return None
    return data


def bad_request():
    return api_error(400, "bad_request", "Некорректный запрос")


def auth_post(view):
    # Check the method first, then apply CSRF protection to every accepted POST.
    return csrf_exempt(require_POST(csrf_protect(never_cache(view))))


@require_GET
def registration_page(request):
    return render(request, "users/registration.html")


@require_GET
def login_page(request):
    return render(request, "users/login.html")


@auth_post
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
        if isinstance(error.__cause__, UniqueViolation) and User.objects.filter(email=email).exists():
            return api_error(422, "email_taken", EMAIL_TAKEN, {"email": EMAIL_TAKEN})
        raise
    return JsonResponse({"id": user.pk}, status=201)


def csrf_failure(request, reason=""):
    return api_error(403, "csrf_failed", "Запрос отклонён")


@require_GET
@never_cache
def index(request):
    return redirect("trips-page" if request.user.is_authenticated else "login-page")


@require_GET
@never_cache
def trips_page(request):
    try:
        require_actor(request)
    except AuthenticationRequired:
        return redirect("login-page")
    return render(request, "users/trips.html")


@auth_post
def login(request):
    data = json_object(request)
    if data is None:
        return bad_request()

    raw_email = data.get("email")
    email = normalize_email(raw_email) if isinstance(raw_email, str) else ""
    password = data.get("password")
    if valid_email(email) and isinstance(password, str):
        user = authenticate(request, email=email, password=password)
        if user is not None:
            start_session(request, user)
            return JsonResponse({"id": user.pk})
    return api_error(401, "invalid_credentials", "Неверный email или пароль")


@auth_post
def logout(request):
    try:
        require_actor(request)
    except AuthenticationRequired:
        return api_error(401, "auth_required", "Войдите в аккаунт")

    if json_object(request) != {}:
        return bad_request()

    end_session(request)
    return HttpResponse(status=204)
