from django.urls import path

from . import views

urlpatterns = [
    path("trips/<str:trip_id>/places/new/", views.place_create_page, name="place-create-page"),
    path("api/v1/trips/<str:trip_id>/places/preview", views.place_preview_api, name="api-place-preview"),
    path("api/v1/trips/<str:trip_id>/places", views.places_collection_api, name="api-places"),
]
