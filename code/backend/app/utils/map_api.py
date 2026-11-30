"""Best-effort destination enrichment; public Nominatim requests never queue."""
import logging
import math
import threading
import time

import httpx

from app.config import settings

logger = logging.getLogger(__name__)
_request_lock = threading.Lock()
_next_request_at = 0.0


def geocode_destination(name: str) -> dict | None:
    global _next_request_at
    if not settings.MAP_API_ENABLED or not name.strip():
        return None
    # Single-worker public-service usage: skip busy/rate-limited lookups instead
    # of delaying post creation. Stored destinations are the persistent cache.
    if not _request_lock.acquire(blocking=False):
        logger.info("Destination geocoding skipped: request in progress")
        return None
    attempted = False
    try:
        if time.monotonic() < _next_request_at:
            logger.info("Destination geocoding skipped: rate limit")
            return None
        attempted = True
        response = httpx.get(
            settings.MAP_API_URL,
            params={"q": name.strip(), "format": "jsonv2", "addressdetails": 1, "limit": 1},
            headers={"User-Agent": settings.MAP_API_USER_AGENT, "Accept-Language": "en"},
            timeout=3.0,
        )
        response.raise_for_status()
        results = response.json()
        if not isinstance(results, list) or not results:
            logger.info("Destination geocoding returned no result")
            return None
        result = results[0]
        latitude, longitude = float(result["lat"]), float(result["lon"])
        if not (math.isfinite(latitude) and math.isfinite(longitude)
                and -90 <= latitude <= 90 and -180 <= longitude <= 180):
            raise ValueError("invalid coordinates")
        country = result.get("address", {}).get("country")
        if country is not None and (not isinstance(country, str) or len(country) > 255):
            raise ValueError("invalid country")
        return {"country": country, "latitude": latitude, "longitude": longitude}
    except (httpx.HTTPError, ValueError, TypeError, KeyError, AttributeError, IndexError) as exc:
        logger.warning("Destination geocoding failed (%s)", type(exc).__name__)
        return None
    finally:
        if attempted:
            _next_request_at = time.monotonic() + 1.0
        _request_lock.release()
