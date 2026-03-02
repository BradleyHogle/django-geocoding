import logging

from django.db import IntegrityError, transaction
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

logger = logging.getLogger(__name__)

from geocoding.serializers import (
    GeocodeRequestSerializer,
    ReverseGeocodeRequestSerializer,
    AddressDistanceRequestSerializer,
    DistanceRequestSerializer,
    LocationSerializer,
)
from geocoding.services import geocode_address, reverse_geocode, GeocodingError
from geocoding.models import Location, to_e6
from geocoding.utils import haversine


def _get_or_create_location(query_input, defaults):
    try:
        with transaction.atomic():
            location, created = Location.objects.get_or_create(
                query_input=query_input, defaults=defaults,
            )
    except IntegrityError:
        location = Location.objects.filter(query_input=query_input).first()
        if location is None:
            location = Location.objects.filter(
                lat_e6=to_e6(defaults["latitude"]),
                lng_e6=to_e6(defaults["longitude"]),
            ).first()
        created = False
    return location, created


class GeocodeView(APIView):
    def post(self, request):
        serializer = GeocodeRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        normalized_address = serializer.validated_data["address"].lower()

        cached = Location.objects.filter(query_input=normalized_address).first()
        if cached:
            logger.debug("Cache hit for address: %s", normalized_address)
            return Response(LocationSerializer(cached).data, status=status.HTTP_200_OK)

        logger.debug("Cache miss for address: %s", normalized_address)
        try:
            result = geocode_address(normalized_address)
        except GeocodingError as e:
            logger.warning("Geocoding failed for '%s': %s", normalized_address, e)
            return Response({"error": str(e)}, status=status.HTTP_502_BAD_GATEWAY)

        location, created = _get_or_create_location(
            query_input=normalized_address,
            defaults={
                "formatted_address": result["formatted_address"],
                "latitude": result["lat"],
                "longitude": result["lng"],
                "place_id": result.get("place_id"),
            },
        )
        resp_status = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response(LocationSerializer(location).data, status=resp_status)


class ReverseGeocodeView(APIView):
    def post(self, request):
        serializer = ReverseGeocodeRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        lat = serializer.validated_data["lat"]
        lng = serializer.validated_data["lng"]

        cached = Location.objects.filter(lat_e6=to_e6(lat), lng_e6=to_e6(lng)).first()
        if cached:
            logger.debug("Cache hit for coordinates: %s, %s", lat, lng)
            return Response({"formatted_address": cached.formatted_address}, status=status.HTTP_200_OK)

        logger.debug("Cache miss for coordinates: %s, %s", lat, lng)
        try:
            result = reverse_geocode(lat, lng)
        except GeocodingError as e:
            logger.warning("Reverse geocoding failed for %s, %s: %s", lat, lng, e)
            return Response({"error": str(e)}, status=status.HTTP_502_BAD_GATEWAY)

        _get_or_create_location(
            query_input=f"{lat},{lng}",
            defaults={
                "formatted_address": result["formatted_address"],
                "latitude": lat,
                "longitude": lng,
                "place_id": result.get("place_id"),
            },
        )

        return Response({"formatted_address": result["formatted_address"]}, status=status.HTTP_200_OK)


class DistanceView(APIView):
    def get(self, request):
        serializer = DistanceRequestSerializer(data=request.query_params)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        distance = haversine(data["lat1"], data["lon1"], data["lat2"], data["lon2"])
        return Response({"distance_km": distance}, status=status.HTTP_200_OK)


class AddressDistanceView(APIView):
    def post(self, request):
        serializer = AddressDistanceRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        from_address = serializer.validated_data["from_address"].lower()
        to_address = serializer.validated_data["to_address"].lower()

        try:
            from_location = self._resolve(from_address)
            to_location = self._resolve(to_address)
        except GeocodingError as e:
            return Response({"error": str(e)}, status=status.HTTP_502_BAD_GATEWAY)

        distance = haversine(
            from_location["lat"], from_location["lng"],
            to_location["lat"], to_location["lng"],
        )

        return Response({
            "from": {
                "address": from_address,
                "formatted_address": from_location["formatted_address"],
                "latitude": from_location["lat"],
                "longitude": from_location["lng"],
            },
            "to": {
                "address": to_address,
                "formatted_address": to_location["formatted_address"],
                "latitude": to_location["lat"],
                "longitude": to_location["lng"],
            },
            "distance_km": distance,
        }, status=status.HTTP_200_OK)

    def _resolve(self, address):
        cached = Location.objects.filter(query_input=address).first()
        if cached:
            return {
                "formatted_address": cached.formatted_address,
                "lat": cached.latitude,
                "lng": cached.longitude,
            }

        result = geocode_address(address)
        _get_or_create_location(
            query_input=address,
            defaults={
                "formatted_address": result["formatted_address"],
                "latitude": result["lat"],
                "longitude": result["lng"],
                "place_id": result.get("place_id"),
            },
        )
        return result
