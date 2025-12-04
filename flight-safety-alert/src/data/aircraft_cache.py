"""Local aircraft information cache.

Loads a small CSV mapping icao24 -> registration, type, manufacturer, airline where available.
Provides a refresh method and a DB loader function to populate a cache table.
"""
from __future__ import annotations

import os
import csv
import logging
from typing import Dict, Optional

logger = logging.getLogger(__name__)

AIRCRAFT_SAMPLE = os.path.join("sample_data", "sample_flights.csv")

# In-memory map icao24 -> info dict
_aircraft_map: Dict[str, Dict[str, Optional[str]]] = {}


def load_from_csv(path: Optional[str] = None) -> int:
    """Load aircraft info from CSV (best-effort). Returns count."""
    path = path or AIRCRAFT_SAMPLE
    if not os.path.exists(path):
        logger.warning("Aircraft sample CSV not found: %s", path)
        return 0

    count = 0
    try:
        with open(path, newline="", encoding="utf8") as fh:
            reader = csv.DictReader(fh)
            for row in reader:
                icao = (row.get("icao24") or row.get("flight_id") or "").lower()
                if not icao:
                    continue
                info = {
                    "registration": row.get("registration") or row.get("flight_id"),
                    "aircraft_type": row.get("aircraft_type"),
                    "manufacturer": row.get("manufacturer"),
                    "airline": row.get("origin") or row.get("destination")
                }
                _aircraft_map[icao] = info
                count += 1
    except Exception:
        logger.exception("Error loading aircraft CSV: %s", path)

    logger.info("Loaded %d aircraft entries from %s", count, path)
    return count


def get_aircraft_info(icao24: str) -> Dict[str, Optional[str]]:
    return _aircraft_map.get((icao24 or "").lower(), {})


def refresh(path: Optional[str] = None) -> int:
    _aircraft_map.clear()
    return load_from_csv(path)


def db_load_into(session, table_name: str = "aircraft_cache") -> int:
    """Persist cache into DB table. session is SQLAlchemy session. Returns count."""
    try:
        count = 0
        for icao, info in _aircraft_map.items():
            # Use raw SQL insert for simplicity; table should exist
            session.execute(
                f"INSERT INTO {table_name} (icao24, registration, aircraft_type, manufacturer, airline)"
                " VALUES (:icao, :reg, :atype, :manu, :air)"
                , {"icao": icao, "reg": info.get("registration"), "atype": info.get("aircraft_type"), "manu": info.get("manufacturer"), "air": info.get("airline")}
            )
            count += 1
        session.commit()
        logger.info("Persisted %d aircraft rows to %s", count, table_name)
        return count
    except Exception:
        logger.exception("Failed to persist aircraft cache to DB")
        session.rollback()
        return 0
