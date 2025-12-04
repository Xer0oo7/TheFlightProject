"""Ingest worker: poll OpenSky (or replay), enrich, persist, and emit candidate pairs.

Design goals:
- Work in REPLAY_MODE using sample CSV without external services.
- Enrich each state with aircraft info and METAR when available.
- Prefilter candidate pairs using H3 buckets then BallTree neighbor search.
- Persist raw/enriched states to a DB when configured, otherwise use a lightweight
  SQLite fallback (file: data/ingest.db) so local runs are reproducible.
- Emit candidate pairs into an in-memory asyncio.Queue for downstream processing.

This module keeps external dependencies optional and falls back to safe
implementations so CI and local development remain fast.
"""
from __future__ import annotations

import os
import asyncio
import logging
from typing import Iterable, Dict, Any, Tuple, Optional, List
import sqlite3
import json
from datetime import datetime

from src.data.opensky_client import OpenSkyClient, RawState, load_sample_csv
from src.data.metar_client import get_metar
from src.data.aircraft_cache import get_aircraft_info, load_from_csv as load_aircraft_cache
from src.utils.h3_index import latlon_to_h3, group_points_by_h3
from src.utils.balltree_index import build_balltree, query_radius_pairs
from src.utils.geo import haversine_distance_m, project_position

LOG = logging.getLogger(__name__)

# Config via env
REPLAY_MODE = os.getenv("REPLAY_MODE", "1") in ("1", "true", "True")
OPENSKY_POLL_INTERVAL_S = int(os.getenv("OPENSKY_POLL_INTERVAL_S", "5"))
H3_RESOLUTION = int(os.getenv("H3_RESOLUTION", "6"))
BALLTREE_RADIUS_M = float(os.getenv("BALLTREE_RADIUS_M", "1000"))
# Persistence control: default to False to skip SQL for fast local runs
PERSISTENCE_ENABLED = os.getenv("PERSISTENCE_ENABLED", "0") in ("1", "true", "True")
SQLITE_PATH = os.path.join(os.getcwd(), "data", "ingest.db")


def _ensure_sqlite_db(path: str):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    conn = sqlite3.connect(path)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS raw_states (
            id TEXT PRIMARY KEY,
            json TEXT,
            ts TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS enriched_states (
            id TEXT PRIMARY KEY,
            json TEXT,
            ts TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.commit()
    return conn


class IngestWorker:
    """Polls OpenSky or replays CSV, enriches and persists states, yields candidate pairs.

    Usage:
        worker = IngestWorker()
        await worker.run_once()  # single iteration in replay/debug
        await worker.run_loop()  # continuous loop
    """

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or SQLITE_PATH
        self.conn = None
        self.queue: asyncio.Queue[Tuple[str, str]] = asyncio.Queue()
        self._client = OpenSkyClient()

    def _connect_db(self):
        if not PERSISTENCE_ENABLED:
            return
        if self.conn:
            return
        self.conn = _ensure_sqlite_db(self.db_path)

    def _persist_raw(self, state: RawState):
        if not PERSISTENCE_ENABLED:
            return
        self._connect_db()
        cur = self.conn.cursor()
        sid = state.icao24 + ":" + (state.callsign or "") + ":" + str(state.time_position or "")
        cur.execute("REPLACE INTO raw_states (id, json) VALUES (?, ?)", (sid, json.dumps(state.__dict__, default=str)))
        self.conn.commit()

    def _persist_enriched(self, sid: str, enriched: Dict[str, Any]):
        if not PERSISTENCE_ENABLED:
            return
        self._connect_db()
        cur = self.conn.cursor()
        cur.execute("REPLACE INTO enriched_states (id, json) VALUES (?, ?)", (sid, json.dumps(enriched, default=str)))
        self.conn.commit()

    async def enrich_state(self, state: RawState) -> Dict[str, Any]:
        """Return enriched dict for a RawState.

        Enrichment includes aircraft cache lookup and METAR (best-effort).
        """
        info = get_aircraft_info(state.icao24) or {}
        metar = None
        if state.est_origin_airport:
            try:
                metar = get_metar(state.est_origin_airport)
            except Exception:
                LOG.debug("METAR fetch failed for %s", state.est_origin_airport)

        enriched = {
            "icao24": state.icao24,
            "callsign": state.callsign,
            "lat": state.latitude,
            "lon": state.longitude,
            "baro_altitude": state.baro_altitude,
            "velocity": state.velocity,
            "heading": state.heading,
            "time_position": state.time_position,
            "aircraft_info": info,
            "metar": metar,
        }
        return enriched

    async def run_once(self, sample_csv: Optional[str] = None) -> List[Tuple[str, str]]:
        """Run a single ingestion/enrich/persist iteration and return candidate pairs.

        If sample_csv is provided or REPLAY_MODE is enabled, read sample CSV and process it all.
        Otherwise poll OpenSky once.
        """
        raw_states: List[RawState] = []
        if REPLAY_MODE or sample_csv:
            path = sample_csv or os.path.join(os.getcwd(), "sample_data", "sample_flights.csv")
            raw_states = list(load_sample_csv(path))
            LOG.info("Loaded %d states from sample CSV", len(raw_states))
        else:
            raw = self._client.fetch_once()
            raw_states = raw

        # persist raw and build enriched list
        enriched_list: List[Tuple[str, Dict[str, Any], float, float]] = []
        for s in raw_states:
            try:
                self._persist_raw(s)
            except Exception:
                LOG.debug("Persist raw failed, continuing")
            enriched = await self.enrich_state(s)
            sid = s.icao24 + ":" + (s.callsign or "") + ":" + str(s.time_position or "")
            try:
                self._persist_enriched(sid, enriched)
            except Exception:
                LOG.debug("Persist enriched failed for %s", sid)
            # Only include states with valid lat/lon
            if s.latitude is not None and s.longitude is not None:
                enriched_list.append((sid, enriched, float(s.latitude), float(s.longitude)))

        # H3 grouping then BallTree within groups
        points = [(sid, lat, lon) for (sid, enriched, lat, lon) in enriched_list]
        groups = group_points_by_h3(points, res=H3_RESOLUTION)

        candidate_pairs: List[Tuple[str, str]] = []
        for idx, pts in groups.items():
            tree, ids, coords = build_balltree(pts)
            for a, b in query_radius_pairs(tree, ids, coords, radius_m=BALLTREE_RADIUS_M):
                candidate_pairs.append((a, b))
                # push to queue for downstream processing
                await self.queue.put((a, b))

        LOG.info("Generated %d candidate pairs", len(candidate_pairs))
        return candidate_pairs

    async def run_loop(self, sample_csv: Optional[str] = None):
        """Continuously poll and process. Use Ctrl-C to stop in real runs.

        In REPLAY_MODE this will process the sample CSV once and exit.
        """
        if REPLAY_MODE and sample_csv:
            await self.run_once(sample_csv=sample_csv)
            return

        while True:
            try:
                await self.run_once()
            except Exception:
                LOG.exception("Ingest iteration failed")
            await asyncio.sleep(OPENSKY_POLL_INTERVAL_S)


async def _smoke():
    worker = IngestWorker()
    # ensure aircraft cache has some data when replaying
    try:
        load_aircraft_cache()
    except Exception:
        LOG.debug("No aircraft cache available or failed to load")
    pairs = await worker.run_once()
    print("smoke pairs:", pairs[:20])


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(_smoke())
