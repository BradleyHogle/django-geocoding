# Django Geocoding API

A Django / Django REST Framework service that wraps the Google Maps Geocoding API with DB-level caching and a standalone haversine distance calculator.

## Setup

### Local

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env                   # then fill in values, use local sqlite db url
python manage.py migrate
python manage.py runserver
```

### Docker

```bash
cp .env.example .env                   # then fill in values
docker compose up --build
```

The Compose stack runs PostgreSQL 16 (Alpine) and the Django dev server on port 8000. Migrations run automatically on startup.

### Required `.env` variables

| Variable | Description |
|---|---|
| `DJANGO_SECRET_KEY` | Django secret key |
| `DJANGO_DEBUG` | `True` / `False` |
| `ALLOWED_HOSTS` | Comma-separated list (default: `localhost,127.0.0.1`) |
| `DATABASE_URL` | e.g. `postgres://postgres:postgres@db:5432/geocoding` |
| `GOOGLE_MAPS_API_KEY` | Google Maps Geocoding API key |

## API Endpoints

All routes under `/api/`.

### `GET /api/health/`

Returns `{"status": "ok"}`. No auth required.

### `POST /api/geocode/`

Forward geocode an address string. Returns a cached `Location` record (HTTP 200) or creates a new one via Google (HTTP 201).

```json
// Request
{"address": "Beverly Centre"}

// Response (201)
{"id": 1, "query_input": "beverly centre", "formatted_address": "8500 Beverly Blvd, Los Angeles, CA 90048, USA", "latitude": 34.0736, "longitude": -118.3786, "created_at": "..."}
```

- `query_input` is normalized to lowercase before lookup and storage.
- On cache hit (same `query_input` already in DB), Google is not called.
- Returns HTTP 400 for missing/empty address, HTTP 502 on Google API failure.

### `POST /api/reverse-geocode/`

Reverse geocode lat/lng pair. Checks DB for matching `Location` first; falls back to Google.

```json
// Request
{"lat": 34.0736, "lng": -118.3786}

// Response (200)
{"formatted_address": "8500 Beverly Blvd, Los Angeles, CA 90048, USA"}
```

- Returns HTTP 400 if lat/lng are missing or out of range, HTTP 502 on Google API failure.

### `POST /api/address-distance/`

Accept two free-text addresses, geocode both (using DB cache when available), and return the distance between them in a single request.

```json
// Request
{"from_address": "NYC", "to_address": "LA"}

// Response (200)
{
  "from": {"address": "nyc", "formatted_address": "New York, NY, USA", "latitude": 40.7128, "longitude": -74.006},
  "to": {"address": "la", "formatted_address": "Los Angeles, CA, USA", "latitude": 34.0522, "longitude": -118.2437},
  "distance_km": 3940.069
}
```

- Geocode results are cached to `Location` — repeated lookups skip Google.
- Returns HTTP 400 for missing/empty addresses, HTTP 502 on Google API failure.

### `GET /api/distance/?lat1=...&lon1=...&lat2=...&lon2=...`

Compute distance between two coordinate pairs using the haversine formula. No external API calls.

```json
// Response (200)
{"distance_km": 3940.069}
```

- Returns HTTP 400 if any parameter is missing or non-numeric.


## Architecture Notes

**Caching layer:** `GeocodeView` and `AddressDistanceView` use the `Location` table as a write-through cache. The address is lowercased before both lookup and insert, so `"Beverly Centre"` and `"beverly centre"` are the same cache key. `ReverseGeocodeView` matches coordinates using E6-scaled integers (`lat_e6`, `lng_e6`) for lookups and persists results back to the cache.

**Service layer (`services.py`):** Two functions wrap the Google Geocoding API. Both raise `GeocodingError` on any failure (non-200 HTTP, non-OK status, timeout, empty results). Both return a `place_id` when available.

**Model constraints:** `Location` enforces `UniqueConstraint` on `(lat_e6, lng_e6)` (E6-scaled integer coordinates) and a separate `UniqueConstraint` on `query_input`. It validates coordinate ranges with Django validators, stores E6 integers via `save()` override, and has a composite index on the `(lat_e6, lng_e6)` pair for query performance. Additional fields include `place_id` (optional, indexed).

**Haversine (`utils.py`):** Pure-stdlib implementation using `math`. Supports `km` (default) and `miles`. Validates input types and coordinate ranges.

## Tests

```bash
pytest
pytest -v               # verbose
pytest geocoding/tests/test_views.py   # single module
```

All tests are self-contained, no network calls. Google API interactions are mocked with `unittest.mock.patch` at the `requests.get` level. DB tests use pytest-django's transactional test database (SQLite via `config/settings_test.py`).

| Module | What's covered |
|---|---|
| `test_utils.py` | Zero distance, known distances, antipodal points, unit conversion, type/range errors |
| `test_models.py` | CRUD, blank/range validators, `UniqueConstraint`, `auto_now_add`, lowercase normalization, E6 fields |
| `test_services.py` | Happy path, `ZERO_RESULTS`, HTTP 500, timeout, empty reverse results, API key sourcing, place_id |
| `test_serializers.py` | Valid/invalid input for all request serializers, `LocationSerializer` output shape |
| `test_views.py` | Cache hit/miss, DB record creation, 400/502 error paths, content-type, address-distance flow |
| `test_smoke.py` | Health check |
