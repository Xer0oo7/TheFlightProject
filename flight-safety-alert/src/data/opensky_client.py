"""OpenSky client with replay mode and simple normalization.

Provides:
- OpenSkyClient: poll_loop, fetch_once
- load_sample_csv for replay mode
- dataclasses RawState and EnrichedRawState

Replay mode reads `sample_data/sample_flights.csv` and produces normalized state objects.
"""
from __future__ import annotations

import os
import time
import logging
import csv
from dataclasses import dataclass
from typing import Optional, Callable, List, Dict, Any

import requests

logger = logging.getLogger(__name__)

OPENSKY_URL = "https://opensky-network.org/api/states/all"
REPLAY_MODE = bool(int(os.getenv("REPLAY_MODE", "0")))


@dataclass
class RawState:
    icao24: str
    callsign: Optional[str]
    origin_country: Optional[str]
    time_position: Optional[int]
    last_contact: Optional[int]
    lon: Optional[float]
    lat: Optional[float]
    baro_altitude: Optional[float]
    on_ground: Optional[bool]
    velocity: Optional[float]
    true_track: Optional[float]
    vertical_rate: Optional[float]
    sensors: Optional[List[int]]
    geo_altitude: Optional[float]
    squawk: Optional[str]
    spi: Optional[bool]
    position_source: Optional[int]


@dataclass
class EnrichedRawState(RawState):
    # Placeholder for enrichment fields
    registration: Optional[str] = None
    aircraft_type: Optional[str] = None
    airline: Optional[str] = None


class OpenSkyClient:
    def __init__(self, user: Optional[str] = None, passwd: Optional[str] = None, poll_interval: int = 5):
        self.user = user or os.getenv("OPENSKY_USER")
        self.passwd = passwd or os.getenv("OPENSKY_PASS")
        self.poll_interval = int(os.getenv("OPENSKY_POLL_INTERVAL_S", str(poll_interval)))
        self.session = requests.Session()
        if self.user and self.passwd:
            self.session.auth = (self.user, self.passwd)

    def fetch_once(self, bbox: Optional[List[float]] = None) -> List[RawState]:
        """Fetch states once. If in replay mode, load from sample CSV."""
        if REPLAY_MODE:
            return load_sample_csv()

        params: Dict[str, Any] = {}
        if bbox and len(bbox) == 4:
            params["bbox"] = ",".join(map(str, bbox))

        backoff = 1
        for attempt in range(5):
            try:
                r = self.session.get(OPENSKY_URL, params=params, timeout=10)
                r.raise_for_status()
                data = r.json()
                states = data.get("states", [])
                results: List[RawState] = []
                for s in states:
                    # OpenSky state vector format
                    rs = RawState(
                        icao24=s[0],
                        callsign=s[1].strip() if s[1] else None,
                        origin_country=s[2],
                        time_position=s[3],
                        last_contact=s[4],
                        lon=s[5],
                        lat=s[6],
                        baro_altitude=s[7],
                        on_ground=s[8],
                        velocity=s[9],
                        true_track=s[10],
                        vertical_rate=s[11],
                        sensors=s[12],
                        geo_altitude=s[13],
                        squawk=s[14],
                        spi=s[15],
                        position_source=s[16],
                    )
                    results.append(rs)

                return results
            except Exception as e:
                logger.warning(f"OpenSky fetch attempt {attempt} failed: {e}")
                time.sleep(backoff)
                backoff = min(backoff * 2, 30)

        logger.error("OpenSky fetch failed after retries")
        return []

    def poll_loop(self, on_state_callback: Callable[[RawState], None], bbox: Optional[List[float]] = None):
        """Continuously poll OpenSky and call callback for each state."""
        logger.info("Starting OpenSky poll loop (replay=%s)", REPLAY_MODE)
        while True:
            states = self.fetch_once(bbox=bbox)
            now = int(time.time())
            for s in states:
                try:
                    on_state_callback(s)
                except Exception:
                    logger.exception("Error in on_state_callback")
            time.sleep(self.poll_interval)


def load_sample_csv(path: str = "sample_data/sample_flights.csv") -> List[RawState]:
    """Load sample CSV and normalize into RawState list for replay/testing.

    Expected CSV columns include: flight_id, timestamp_iso, lat, lon, alt_m, speed_m_s, heading
    We'll map these into a minimal RawState where icao24 is flight_id.
    """
    results: List[RawState] = []
    if not os.path.exists(path):
        logger.error("Sample CSV not found for OpenSky replay: %s", path)
        return results

    try:
        with open(path, newline="", encoding="utf8") as fh:
            reader = csv.DictReader(fh)
            for row in reader:
                try:
                    icao = row.get("flight_id") or row.get("icao24") or ""
                    lat = float(row.get("lat", "0")) if row.get("lat") else None
                    lon = float(row.get("lon", "0")) if row.get("lon") else None
                    alt = float(row.get("alt_m", "0")) if row.get("alt_m") else None
                    speed = float(row.get("speed_m_s", "0")) if row.get("speed_m_s") else None
                    heading = float(row.get("heading", "0")) if row.get("heading") else None

                    rs = RawState(
                        icao24=icao.lower(),
                        callsign=row.get("flight_id"),
                        origin_country=None,
                        time_position=None,
                        last_contact=None,
                        lon=lon,
                        lat=lat,
                        baro_altitude=alt,
                        on_ground=False,
                        velocity=speed,
                        true_track=heading,
                        vertical_rate=None,
                        sensors=None,
                        geo_altitude=alt,
                        squawk=None,
                        spi=False,
                        position_source=0,
                    )
                    results.append(rs)
                except Exception:
                    logger.exception("Error parsing sample CSV row: %s", row)
    except Exception:
        logger.exception("Failed reading sample CSV for OpenSky replay")

    logger.info("Loaded %d sample states from %s", len(results), path)
    return results
