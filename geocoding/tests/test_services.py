import pytest
from unittest.mock import patch, MagicMock
from django.conf import settings
from geocoding.services import geocode_address, reverse_geocode, GeocodingError


def _mock_google_response(status="OK", results=None, http_status=200):
    mock_resp = MagicMock()
    mock_resp.status_code = http_status
    if results is None:
        results = [
            {
                "formatted_address": "8500 Beverly Blvd, Los Angeles, CA 90048, USA",
                "geometry": {"location": {"lat": 34.0736, "lng": -118.3786}},
                "place_id": "ChIJRx5D7mC7woARG9eO80ydRKI",
            }
        ]
    mock_resp.json.return_value = {"status": status, "results": results}
    return mock_resp


@patch("geocoding.services.requests.get")
def test_geocode_address_returns_expected_dict(mock_get):
    mock_get.return_value = _mock_google_response()
    result = geocode_address("beverly centre")
    assert "formatted_address" in result
    assert "lat" in result
    assert "lng" in result
    assert "place_id" in result
    assert isinstance(result["formatted_address"], str)
    assert isinstance(result["lat"], float)
    assert isinstance(result["lng"], float)


@patch("geocoding.services.requests.get")
def test_geocode_lat_lng_are_floats_in_valid_range(mock_get):
    mock_get.return_value = _mock_google_response()
    result = geocode_address("test")
    assert -90 <= result["lat"] <= 90
    assert -180 <= result["lng"] <= 180


@patch("geocoding.services.requests.get")
def test_geocode_short_input_expands_to_full_address(mock_get):
    mock_get.return_value = _mock_google_response()
    result = geocode_address("beverly centre")
    assert "8500 Beverly Blvd" in result["formatted_address"]


@patch("geocoding.services.requests.get")
def test_geocode_google_zero_results_raises_geocoding_error(mock_get):
    mock_get.return_value = _mock_google_response(status="ZERO_RESULTS", results=[])
    with pytest.raises(GeocodingError):
        geocode_address("xyznonexistent")


@patch("geocoding.services.requests.get")
def test_geocode_non_200_http_response_raises_geocoding_error(mock_get):
    mock_get.return_value = _mock_google_response(http_status=500)
    with pytest.raises(GeocodingError):
        geocode_address("test")


@patch("geocoding.services.requests.get")
def test_geocode_timeout_raises_geocoding_error(mock_get):
    import requests as req
    mock_get.side_effect = req.exceptions.Timeout()
    with pytest.raises(GeocodingError, match="request failed"):
        geocode_address("test")


@patch("geocoding.services.requests.get")
def test_geocode_connection_error_raises_geocoding_error(mock_get):
    import requests as req
    mock_get.side_effect = req.exceptions.ConnectionError()
    with pytest.raises(GeocodingError, match="request failed"):
        geocode_address("test")


@patch("geocoding.services.requests.get")
def test_reverse_geocode_connection_error_raises_geocoding_error(mock_get):
    import requests as req
    mock_get.side_effect = req.exceptions.ConnectionError()
    with pytest.raises(GeocodingError, match="request failed"):
        reverse_geocode(34.0, -118.0)


@patch("geocoding.services.requests.get")
def test_reverse_geocode_returns_dict_with_formatted_address(mock_get):
    mock_get.return_value = _mock_google_response()
    result = reverse_geocode(34.0736, -118.3786)
    assert isinstance(result, dict)
    assert "formatted_address" in result
    assert "place_id" in result
    assert isinstance(result["formatted_address"], str)
    assert len(result["formatted_address"]) > 0


@patch("geocoding.services.requests.get")
def test_reverse_geocode_empty_results_raises_geocoding_error(mock_get):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"status": "OK", "results": []}
    mock_get.return_value = mock_resp
    with pytest.raises(GeocodingError, match="No address found"):
        reverse_geocode(0.0, 0.0)


@patch("geocoding.services.requests.get")
def test_api_key_read_from_settings_not_hardcoded(mock_get):
    mock_get.return_value = _mock_google_response()
    geocode_address("test")
    call_kwargs = mock_get.call_args
    params = call_kwargs.kwargs.get("params", {})
    assert params.get("key") == settings.GOOGLE_MAPS_API_KEY
