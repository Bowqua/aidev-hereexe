from django.urls import path

from . import views

urlpatterns = [
    path("trips/<str:trip_id>/budget/", views.trip_budget_page, name="trip-budget-page"),
    path("api/v1/trips/<str:trip_id>/budget", views.trip_budget_api, name="api-trip-budget"),
]
