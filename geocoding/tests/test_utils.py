import pytest
from geocoding.utils import haversine


def test_identical_coordinates_return_zero():
    assert haversine(34.0, -118.0, 34.0, -118.0) == 0.0


def test_known_distance_nyc_to_la():
    distance = haversine(40.7128, -74.0060, 34.0522, -118.2437)
    assert abs(distance - 3940) <= 5


def test_negative_coordinates_southern_hemisphere():
    # Sydney to Buenos Aires
    distance = haversine(-33.8688, 151.2093, -34.6037, -58.3816)
    assert distance > 0
    assert isinstance(distance, float)


def test_antipodal_points_return_half_circumference():
    distance = haversine(0, 0, 0, 180)
    assert abs(distance - 20015) <= 5


def test_non_numeric_input_raises_type_error():
    with pytest.raises(TypeError):
        haversine("a", "b", 0, 0)


def test_out_of_range_lat_raises_value_error():
    with pytest.raises(ValueError):
        haversine(999, 0, 0, 0)


def test_miles_unit_is_smaller_than_km():
    km = haversine(40.7128, -74.0060, 34.0522, -118.2437)
    miles = haversine(40.7128, -74.0060, 34.0522, -118.2437, unit="miles")
    assert abs(miles / km - 0.621371) < 0.001
