import pytest
from unittest.mock import patch, MagicMock
from geocoding.models import Location
from geocoding.services import GeocodingError


# --- Geocode endpoint ---

@pytest.mark.django_db
@patch("geocoding.services.requests.get")
def test_geocode_valid_request_returns_200(mock_get, client):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "status": "OK",
        "results": [
            {
                "formatted_address": "8500 Beverly Blvd, Los Angeles, CA 90048, USA",
                "geometry": {"location": {"lat": 34.0736, "lng": -118.3786}},
            }
        ],
    }
    mock_get.return_value = mock_resp
    # First call creates (201), so pre-seed for cache hit (200)
    Location.objects.create(
        query_input="beverly centre",
        formatted_address="8500 Beverly Blvd, Los Angeles, CA 90048, USA",
        latitude=34.0736,
        longitude=-118.3786,
    )
    response = client.post(
        "/api/geocode/",
        {"address": "Beverly Centre"},
        content_type="application/json",
    )
    assert response.status_code == 200
    assert "formatted_address" in response.json()


@pytest.mark.django_db
def test_geocode_missing_address_returns_400(client):
    response = client.post("/api/geocode/", {}, content_type="application/json")
    assert response.status_code == 400


@pytest.mark.django_db
def test_geocode_empty_address_returns_400(client):
    response = client.post(
        "/api/geocode/", {"address": ""}, content_type="application/json"
    )
    assert response.status_code == 400


@pytest.mark.django_db
@patch("geocoding.services.requests.get")
def test_geocode_cache_hit_does_not_call_google(mock_get, client):
    Location.objects.create(
        query_input="beverly centre",
        formatted_address="8500 Beverly Blvd, Los Angeles, CA 90048, USA",
        latitude=34.0736,
        longitude=-118.3786,
    )
    client.post(
        "/api/geocode/",
        {"address": "Beverly Centre"},
        content_type="application/json",
    )
    mock_get.assert_not_called()


@pytest.mark.django_db
@patch("geocoding.services.requests.get")
def test_geocode_cache_miss_calls_google_exactly_once(mock_get, client):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "status": "OK",
        "results": [
            {
                "formatted_address": "8500 Beverly Blvd, Los Angeles, CA 90048, USA",
                "geometry": {"location": {"lat": 34.0736, "lng": -118.3786}},
            }
        ],
    }
    mock_get.return_value = mock_resp
    client.post(
        "/api/geocode/",
        {"address": "Beverly Centre"},
        content_type="application/json",
    )
    assert mock_get.call_count == 1


@pytest.mark.django_db
@patch("geocoding.services.requests.get")
def test_geocode_new_address_creates_db_record(mock_get, client):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "status": "OK",
        "results": [
            {
                "formatted_address": "8500 Beverly Blvd, Los Angeles, CA 90048, USA",
                "geometry": {"location": {"lat": 34.0736, "lng": -118.3786}},
            }
        ],
    }
    mock_get.return_value = mock_resp
    client.post(
        "/api/geocode/",
        {"address": "Beverly Centre"},
        content_type="application/json",
    )
    assert Location.objects.count() == 1


@pytest.mark.django_db
@patch("geocoding.views.geocode_address", side_effect=GeocodingError("ZERO_RESULTS"))
def test_geocode_google_error_returns_502(mock_geocode, client):
    response = client.post(
        "/api/geocode/",
        {"address": "xyznonexistent"},
        content_type="application/json",
    )
    assert response.status_code == 502
    assert "error" in response.json()


# --- Reverse geocode endpoint ---

@pytest.mark.django_db
@patch("geocoding.services.requests.get")
def test_reverse_geocode_valid_request_returns_200(mock_get, client):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "status": "OK",
        "results": [
            {
                "formatted_address": "8500 Beverly Blvd, Los Angeles, CA 90048, USA",
                "place_id": "ChIJRx5D7mC7woARG9eO80ydRKI",
            }
        ],
    }
    mock_get.return_value = mock_resp
    response = client.post(
        "/api/reverse-geocode/",
        {"lat": 34.0736, "lng": -118.3786},
        content_type="application/json",
    )
    assert response.status_code == 200
    assert "formatted_address" in response.json()


@pytest.mark.django_db
def test_reverse_geocode_invalid_lat_returns_400(client):
    response = client.post(
        "/api/reverse-geocode/",
        {"lat": 999, "lng": 0},
        content_type="application/json",
    )
    assert response.status_code == 400


@pytest.mark.django_db
@patch("geocoding.views.reverse_geocode", side_effect=GeocodingError("API error"))
def test_reverse_geocode_google_error_returns_502(mock_reverse, client):
    response = client.post(
        "/api/reverse-geocode/",
        {"lat": 34.0, "lng": -118.0},
        content_type="application/json",
    )
    assert response.status_code == 502


# --- Distance endpoint ---

@pytest.mark.django_db
def test_distance_valid_params_returns_200(client):
    response = client.get(
        "/api/distance/",
        {"lat1": "40.7128", "lon1": "-74.0060", "lat2": "34.0522", "lon2": "-118.2437"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "distance_km" in data
    assert isinstance(data["distance_km"], float)


@pytest.mark.django_db
def test_distance_missing_params_returns_400(client):
    response = client.get(
        "/api/distance/",
        {"lat1": "40.7128", "lon1": "-74.0060", "lat2": "34.0522"},
    )
    assert response.status_code == 400


@pytest.mark.django_db
def test_distance_non_numeric_params_returns_400(client):
    response = client.get(
        "/api/distance/",
        {"lat1": "abc", "lon1": "-74.0060", "lat2": "34.0522", "lon2": "-118.2437"},
    )
    assert response.status_code == 400


@pytest.mark.django_db
@patch("geocoding.services.requests.get")
def test_distance_does_not_call_google_api(mock_get, client):
    client.get(
        "/api/distance/",
        {"lat1": "40.7128", "lon1": "-74.0060", "lat2": "34.0522", "lon2": "-118.2437"},
    )
    mock_get.assert_not_called()


# --- Reverse geocode persistence ---

@pytest.mark.django_db
@patch("geocoding.services.requests.get")
def test_reverse_geocode_persists_result_to_db(mock_get, client):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "status": "OK",
        "results": [
            {
                "formatted_address": "8500 Beverly Blvd, Los Angeles, CA 90048, USA",
                "place_id": "ChIJRx5D7mC7woARG9eO80ydRKI",
            }
        ],
    }
    mock_get.return_value = mock_resp
    client.post(
        "/api/reverse-geocode/",
        {"lat": 34.0736, "lng": -118.3786},
        content_type="application/json",
    )
    assert Location.objects.count() == 1
    loc = Location.objects.first()
    assert loc.formatted_address == "8500 Beverly Blvd, Los Angeles, CA 90048, USA"
    assert loc.latitude == 34.0736
    assert loc.longitude == -118.3786
    assert loc.place_id == "ChIJRx5D7mC7woARG9eO80ydRKI"


@pytest.mark.django_db
@patch("geocoding.services.requests.get")
def test_reverse_geocode_cache_hit_does_not_call_google(mock_get, client):
    Location.objects.create(
        query_input="34.0736,-118.3786",
        formatted_address="8500 Beverly Blvd, Los Angeles, CA 90048, USA",
        latitude=34.0736,
        longitude=-118.3786,
    )
    client.post(
        "/api/reverse-geocode/",
        {"lat": 34.0736, "lng": -118.3786},
        content_type="application/json",
    )
    mock_get.assert_not_called()


# --- Address distance endpoint ---

@pytest.mark.django_db
@patch("geocoding.services.requests.get")
def test_address_distance_returns_200_with_distance(mock_get, client):
    def side_effect(*args, **kwargs):
        params = kwargs.get("params", {})
        address = params.get("address", "")
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        if "nyc" in address:
            mock_resp.json.return_value = {
                "status": "OK",
                "results": [{
                    "formatted_address": "New York, NY, USA",
                    "geometry": {"location": {"lat": 40.7128, "lng": -74.0060}},
                }],
            }
        else:
            mock_resp.json.return_value = {
                "status": "OK",
                "results": [{
                    "formatted_address": "Los Angeles, CA, USA",
                    "geometry": {"location": {"lat": 34.0522, "lng": -118.2437}},
                }],
            }
        return mock_resp

    mock_get.side_effect = side_effect
    response = client.post(
        "/api/address-distance/",
        {"from_address": "NYC", "to_address": "LA"},
        content_type="application/json",
    )
    assert response.status_code == 200
    data = response.json()
    assert "distance_km" in data
    assert isinstance(data["distance_km"], float)
    assert "from" in data
    assert "to" in data
    assert data["from"]["formatted_address"] == "New York, NY, USA"
    assert data["to"]["formatted_address"] == "Los Angeles, CA, USA"


@pytest.mark.django_db
def test_address_distance_missing_field_returns_400(client):
    response = client.post(
        "/api/address-distance/",
        {"from_address": "NYC"},
        content_type="application/json",
    )
    assert response.status_code == 400


@pytest.mark.django_db
@patch("geocoding.views.geocode_address", side_effect=GeocodingError("ZERO_RESULTS"))
def test_address_distance_google_error_returns_502(mock_geocode, client):
    response = client.post(
        "/api/address-distance/",
        {"from_address": "xyznonexistent", "to_address": "also bad"},
        content_type="application/json",
    )
    assert response.status_code == 502
    assert "error" in response.json()


@pytest.mark.django_db
@patch("geocoding.services.requests.get")
def test_address_distance_uses_cache(mock_get, client):
    Location.objects.create(
        query_input="nyc",
        formatted_address="New York, NY, USA",
        latitude=40.7128,
        longitude=-74.0060,
    )
    Location.objects.create(
        query_input="la",
        formatted_address="Los Angeles, CA, USA",
        latitude=34.0522,
        longitude=-118.2437,
    )
    response = client.post(
        "/api/address-distance/",
        {"from_address": "NYC", "to_address": "LA"},
        content_type="application/json",
    )
    assert response.status_code == 200
    mock_get.assert_not_called()


# --- General ---

@pytest.mark.django_db
@patch("geocoding.services.requests.get")
def test_all_endpoints_return_json_content_type(mock_get, client):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "status": "OK",
        "results": [
            {
                "formatted_address": "Test",
                "geometry": {"location": {"lat": 34.0, "lng": -118.0}},
                "place_id": "ChIJtest",
            }
        ],
    }
    mock_get.return_value = mock_resp

    r1 = client.post(
        "/api/geocode/", {"address": "test"}, content_type="application/json"
    )
    assert r1["Content-Type"] == "application/json"

    r2 = client.post(
        "/api/reverse-geocode/",
        {"lat": 34.0, "lng": -118.0},
        content_type="application/json",
    )
    assert r2["Content-Type"] == "application/json"

    r3 = client.get(
        "/api/distance/",
        {"lat1": "40.0", "lon1": "-74.0", "lat2": "34.0", "lon2": "-118.0"},
    )
    assert r3["Content-Type"] == "application/json"

    r4 = client.post(
        "/api/address-distance/",
        {"from_address": "test from", "to_address": "test to"},
        content_type="application/json",
    )
    assert r4["Content-Type"] == "application/json"
