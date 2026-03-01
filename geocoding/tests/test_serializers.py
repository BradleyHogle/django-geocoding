import pytest
from geocoding.serializers import (
    GeocodeRequestSerializer,
    ReverseGeocodeRequestSerializer,
    AddressDistanceRequestSerializer,
    LocationSerializer,
)
from geocoding.models import Location


def test_geocode_request_valid_address_passes():
    s = GeocodeRequestSerializer(data={"address": "1600 Amphitheatre Pkwy"})
    assert s.is_valid()


def test_geocode_request_missing_address_fails():
    s = GeocodeRequestSerializer(data={})
    assert not s.is_valid()
    assert "address" in s.errors


def test_geocode_request_empty_string_fails():
    s = GeocodeRequestSerializer(data={"address": ""})
    assert not s.is_valid()


def test_reverse_geocode_request_valid_lat_lng_passes():
    s = ReverseGeocodeRequestSerializer(data={"lat": 34.0, "lng": -118.0})
    assert s.is_valid()


def test_reverse_geocode_request_out_of_range_lat_fails():
    s = ReverseGeocodeRequestSerializer(data={"lat": 999, "lng": 0})
    assert not s.is_valid()


def test_reverse_geocode_request_out_of_range_lng_fails():
    s = ReverseGeocodeRequestSerializer(data={"lat": 0, "lng": 999})
    assert not s.is_valid()


def test_address_distance_request_valid_passes():
    s = AddressDistanceRequestSerializer(data={"from_address": "NYC", "to_address": "LA"})
    assert s.is_valid()


def test_address_distance_request_missing_to_fails():
    s = AddressDistanceRequestSerializer(data={"from_address": "NYC"})
    assert not s.is_valid()
    assert "to_address" in s.errors


def test_address_distance_request_blank_from_fails():
    s = AddressDistanceRequestSerializer(data={"from_address": "", "to_address": "LA"})
    assert not s.is_valid()


@pytest.mark.django_db
def test_location_serializer_output_shape():
    loc = Location.objects.create(
        query_input="test",
        formatted_address="123 Test St",
        latitude=34.0,
        longitude=-118.0,
    )
    data = LocationSerializer(loc).data
    assert "id" in data
    assert "query_input" in data
    assert "formatted_address" in data
    assert "latitude" in data
    assert "longitude" in data
    assert "created_at" in data
