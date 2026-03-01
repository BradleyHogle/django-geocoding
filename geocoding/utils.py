import math


def haversine(lat1, lon1, lat2, lon2, unit="km"):
    for val in (lat1, lon1, lat2, lon2):
        if not isinstance(val, (int, float)):
            raise TypeError(f"Expected numeric value, got {type(val).__name__}")

    if not (-90 <= lat1 <= 90) or not (-90 <= lat2 <= 90):
        raise ValueError("Latitude must be between -90 and 90")
    if not (-180 <= lon1 <= 180) or not (-180 <= lon2 <= 180):
        raise ValueError("Longitude must be between -180 and 180")

    R = 6371  # Earth's radius in km

    lat1_r, lon1_r = math.radians(lat1), math.radians(lon1)
    lat2_r, lon2_r = math.radians(lat2), math.radians(lon2)

    dlat = lat2_r - lat1_r
    dlon = lon2_r - lon1_r

    a = math.sin(dlat / 2) ** 2 + math.cos(lat1_r) * math.cos(lat2_r) * math.sin(dlon / 2) ** 2
    c = 2 * math.asin(math.sqrt(a))

    distance_km = R * c

    if unit == "miles":
        return distance_km * 0.621371

    return distance_km
