from rest_framework import serializers
from geocoding.models import Location


class GeocodeRequestSerializer(serializers.Serializer):
    address = serializers.CharField(max_length=512, required=True, allow_blank=False)


class ReverseGeocodeRequestSerializer(serializers.Serializer):
    lat = serializers.FloatField(required=True, min_value=-90, max_value=90)
    lng = serializers.FloatField(required=True, min_value=-180, max_value=180)


class AddressDistanceRequestSerializer(serializers.Serializer):
    from_address = serializers.CharField(max_length=512, required=True, allow_blank=False)
    to_address = serializers.CharField(max_length=512, required=True, allow_blank=False)


class DistanceRequestSerializer(serializers.Serializer):
    lat1 = serializers.FloatField(required=True, min_value=-90, max_value=90)
    lon1 = serializers.FloatField(required=True, min_value=-180, max_value=180)
    lat2 = serializers.FloatField(required=True, min_value=-90, max_value=90)
    lon2 = serializers.FloatField(required=True, min_value=-180, max_value=180)


class LocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Location
        fields = ["id", "query_input", "formatted_address", "latitude", "longitude", "created_at"]
        read_only_fields = fields
