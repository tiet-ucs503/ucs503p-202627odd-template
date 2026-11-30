"""Manually enrich a small batch; never run alongside the public-service server."""
import argparse
import logging
import time

from sqlalchemy import or_

from app.config import settings
from app.database import SessionLocal
from app.models.destination import Destination
from app.utils import map_api

logger = logging.getLogger(__name__)


def backfill_destinations(db, limit: int = 100) -> dict:
    if not settings.MAP_API_ENABLED:
        return {"attempted": 0, "updated": 0}
    destinations = (db.query(Destination).filter(or_(Destination.country.is_(None),
                    Destination.latitude.is_(None), Destination.longitude.is_(None)))
                    .order_by(Destination.id).limit(limit).all())
    attempted = updated = 0
    next_request_at = 0.0
    for destination in destinations:
        delay = next_request_at - time.monotonic()
        if delay > 0:
            time.sleep(delay)
        attempted += 1
        try:
            enrichment = map_api.geocode_destination(destination.name)
        except Exception as exc:
            logger.warning("Destination backfill skipped (%s)", type(exc).__name__)
            continue
        finally:
            next_request_at = time.monotonic() + 1.0
        if enrichment is None:
            continue
        changed = False
        for field in ("country", "latitude", "longitude"):
            if getattr(destination, field) is None and enrichment.get(field) is not None:
                setattr(destination, field, enrichment[field])
                changed = True
        if changed:
            db.commit()
            updated += 1
    return {"attempted": attempted, "updated": updated}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=100, help="one-off batch size, 1–1000 (default 100)")
    args = parser.parse_args()
    if not 1 <= args.limit <= 1000:
        parser.error("--limit must be between 1 and 1000")
    logging.basicConfig(level=logging.INFO)
    with SessionLocal() as db:
        print(backfill_destinations(db, args.limit))


if __name__ == "__main__":
    main()
