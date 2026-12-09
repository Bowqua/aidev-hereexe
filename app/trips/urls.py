from django.urls import path

from . import views

urlpatterns = [
    path("trips/new/", views.trip_create_page, name="trip-create-page"),
    path("api/v1/trips", views.trips_collection, name="api-trips"),
]
