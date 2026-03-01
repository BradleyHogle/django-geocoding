import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from geocoding.models import Location


@pytest.mark.django_db
def test_location_can_be_saved_and_retrieved():
    loc = Location.objects.create(
        query_input="test address",
        formatted_address="123 Test St, City, ST 00000",
        latitude=34.0522,
        longitude=-118.2437,
    )
    retrieved = Location.objects.get(pk=loc.pk)
    assert retrieved.query_input == "test address"
    assert retrieved.formatted_address == "123 Test St, City, ST 00000"
    assert retrieved.latitude == 34.0522
    assert retrieved.longitude == -118.2437


@pytest.mark.django_db
def test_query_input_blank_raises_validation_error():
    loc = Location(
        query_input="",
        formatted_address="123 Test St",
        latitude=34.0,
        longitude=-118.0,
    )
    with pytest.raises(ValidationError):
        loc.full_clean()


@pytest.mark.django_db
def test_latitude_out_of_range_raises_validation_error():
    loc = Location(
        query_input="test",
        formatted_address="123 Test St",
        latitude=999,
        longitude=-118.0,
    )
    with pytest.raises(ValidationError):
        loc.full_clean()


@pytest.mark.django_db
def test_longitude_out_of_range_raises_validation_error():
    loc = Location(
        query_input="test",
        formatted_address="123 Test St",
        latitude=34.0,
        longitude=999,
    )
    with pytest.raises(ValidationError):
        loc.full_clean()


@pytest.mark.django_db
def test_get_or_create_does_not_create_duplicate_query_input():
    Location.objects.get_or_create(
        query_input="beverly centre",
        defaults={
            "formatted_address": "Beverly Centre, LA",
            "latitude": 34.0,
            "longitude": -118.0,
        },
    )
    Location.objects.get_or_create(
        query_input="beverly centre",
        defaults={
            "formatted_address": "Beverly Centre, LA",
            "latitude": 34.1,
            "longitude": -118.1,
        },
    )
    assert Location.objects.filter(query_input="beverly centre").count() == 1


@pytest.mark.django_db
def test_unique_together_lat_lng_prevents_duplicate():
    Location.objects.create(
        query_input="place one",
        formatted_address="Place One",
        latitude=34.0522,
        longitude=-118.2437,
    )
    with pytest.raises(IntegrityError):
        Location.objects.create(
            query_input="place two",
            formatted_address="Place Two",
            latitude=34.0522,
            longitude=-118.2437,
        )


@pytest.mark.django_db
def test_created_at_is_set_automatically():
    loc = Location.objects.create(
        query_input="test",
        formatted_address="Test",
        latitude=34.0,
        longitude=-118.0,
    )
    assert loc.created_at is not None


@pytest.mark.django_db
def test_str_returns_formatted_address():
    loc = Location(
        query_input="test",
        formatted_address="123 Test St, City, ST",
        latitude=34.0,
        longitude=-118.0,
    )
    assert str(loc) == "123 Test St, City, ST"


@pytest.mark.django_db
def test_query_input_normalized_to_lowercase_on_save():
    loc = Location.objects.create(
        query_input="Beverly Centre",
        formatted_address="Beverly Centre, LA",
        latitude=34.0,
        longitude=-118.0,
    )
    loc.refresh_from_db()
    assert loc.query_input == "beverly centre"


@pytest.mark.django_db
def test_lat_e6_lng_e6_computed_on_save():
    loc = Location.objects.create(
        query_input="test",
        formatted_address="Test",
        latitude=34.0736,
        longitude=-118.3786,
    )
    loc.refresh_from_db()
    assert loc.lat_e6 == 34073600
    assert loc.lng_e6 == -118378600


@pytest.mark.django_db
def test_place_id_stored_when_provided():
    loc = Location.objects.create(
        query_input="test",
        formatted_address="Test",
        latitude=34.0,
        longitude=-118.0,
        place_id="ChIJRx5D7mC7woARG9eO80ydRKI",
    )
    loc.refresh_from_db()
    assert loc.place_id == "ChIJRx5D7mC7woARG9eO80ydRKI"
