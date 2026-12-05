from django.urls import path

from . import views


urlpatterns = [
    path("register/", views.registration_page, name="register-page"),
    path("login/", views.login_page, name="login-page"),
    path("api/v1/auth/register", views.register, name="register"),
]
