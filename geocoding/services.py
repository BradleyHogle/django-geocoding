import logging

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


class GeocodingError(Exception):
    pass


GEOCODING_BASE_URL = "https://maps.googleapis.com/maps/api/geocode/json"


def geocode_address(address: str) -> dict:
    logger.debug("Geocoding address: %s", address)
    try:
        response = requests.get(
            GEOCODING_BASE_URL,
            params={"address": address, "key": settings.GOOGLE_MAPS_API_KEY},
            timeout=5,
        )
    except requests.exceptions.RequestException as exc:
        raise GeocodingError(f"Google API request failed: {exc}")

    if response.status_code != 200:
        raise GeocodingError(f"HTTP {response.status_code}")

    data = response.json()

    if data.get("status") != "OK":
        raise GeocodingError(data.get("status"))

    result = data["results"][0]
    location = result["geometry"]["location"]
    return {
        "formatted_address": result["formatted_address"],
        "lat": location["lat"],
        "lng": location["lng"],
        "place_id": result.get("place_id"),
    }


def reverse_geocode(lat: float, lng: float) -> dict:
    logger.debug("Reverse geocoding: %s, %s", lat, lng)
    try:
        response = requests.get(
            GEOCODING_BASE_URL,
            params={"latlng": f"{lat},{lng}", "key": settings.GOOGLE_MAPS_API_KEY},
            timeout=5,
        )
    except requests.exceptions.RequestException as exc:
        raise GeocodingError(f"Google API request failed: {exc}")

    if response.status_code != 200:
        raise GeocodingError(f"HTTP {response.status_code}")

    data = response.json()

    if data.get("status") != "OK":
        raise GeocodingError(data.get("status"))

    results = data.get("results", [])
    if not results:
        raise GeocodingError("No address found for coordinates")

    result = results[0]
    return {
        "formatted_address": result["formatted_address"],
        "place_id": result.get("place_id"),
    }
