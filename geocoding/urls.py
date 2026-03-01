from django.urls import path
from django.http import JsonResponse

from geocoding.views import GeocodeView, ReverseGeocodeView, DistanceView, AddressDistanceView


def health_check(request):
    return JsonResponse({"status": "ok"})

urlpatterns = [
    path("health/", health_check),
    path("geocode/", GeocodeView.as_view()),
    path("reverse-geocode/", ReverseGeocodeView.as_view()),
    path("distance/", DistanceView.as_view()),
    path("address-distance/", AddressDistanceView.as_view()),
]
