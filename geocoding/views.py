from django.db import IntegrityError, transaction
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from geocoding.serializers import (
    GeocodeRequestSerializer,
    ReverseGeocodeRequestSerializer,
    AddressDistanceRequestSerializer,
    LocationSerializer,
)
from geocoding.services import geocode_address, reverse_geocode, GeocodingError
from geocoding.models import Location, to_e6
from geocoding.utils import haversine


class GeocodeView(APIView):
    def post(self, request):
        serializer = GeocodeRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        normalized_address = serializer.validated_data["address"].lower()

        cached = Location.objects.filter(query_input=normalized_address).first()
        if cached:
            return Response(LocationSerializer(cached).data, status=status.HTTP_200_OK)

        try:
            result = geocode_address(normalized_address)
        except GeocodingError as e:
            return Response({"error": str(e)}, status=status.HTTP_502_BAD_GATEWAY)

        location = Location.objects.create(
            query_input=normalized_address,
            formatted_address=result["formatted_address"],
            latitude=result["lat"],
            longitude=result["lng"],
            place_id=result.get("place_id"),
        )
        return Response(LocationSerializer(location).data, status=status.HTTP_201_CREATED)


class ReverseGeocodeView(APIView):
    def post(self, request):
        serializer = ReverseGeocodeRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        lat = serializer.validated_data["lat"]
        lng = serializer.validated_data["lng"]

        cached = Location.objects.filter(lat_e6=to_e6(lat), lng_e6=to_e6(lng)).first()
        if cached:
            return Response({"formatted_address": cached.formatted_address}, status=status.HTTP_200_OK)

        try:
            result = reverse_geocode(lat, lng)
        except GeocodingError as e:
            return Response({"error": str(e)}, status=status.HTTP_502_BAD_GATEWAY)

        try:
            with transaction.atomic():
                Location.objects.create(
                    query_input=f"{lat},{lng}",
                    formatted_address=result["formatted_address"],
                    latitude=lat,
                    longitude=lng,
                    place_id=result.get("place_id"),
                )
        except IntegrityError:
            pass

        return Response({"formatted_address": result["formatted_address"]}, status=status.HTTP_200_OK)


class DistanceView(APIView):
    def get(self, request):
        params = ["lat1", "lon1", "lat2", "lon2"]
        missing = [p for p in params if p not in request.query_params]
        if missing:
            return Response(
                {"error": f"Missing required parameters: {', '.join(missing)}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            lat1 = float(request.query_params["lat1"])
            lon1 = float(request.query_params["lon1"])
            lat2 = float(request.query_params["lat2"])
            lon2 = float(request.query_params["lon2"])
        except (ValueError, TypeError):
            return Response(
                {"error": "All parameters must be numeric"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        distance = haversine(lat1, lon1, lat2, lon2)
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
        try:
            with transaction.atomic():
                Location.objects.create(
                    query_input=address,
                    formatted_address=result["formatted_address"],
                    latitude=result["lat"],
                    longitude=result["lng"],
                    place_id=result.get("place_id"),
                )
        except IntegrityError:
            pass
        return result
