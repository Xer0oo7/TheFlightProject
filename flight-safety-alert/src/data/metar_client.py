"""METAR client with TTL caching and graceful fallback.

This module provides get_metar(icao: str) -> dict|None. It caches recent METARs in-memory.
For tests, this can be mocked; in replay mode or on error returns None.
"""
from __future__ import annotations

import os
import time
import logging
from typing import Optional, Dict, Any

import requests

logger = logging.getLogger(__name__)
CACHE_TTL = int(os.getenv("METAR_CACHE_TTL_S", "300"))
REPLAY_MODE = bool(int(os.getenv("REPLAY_MODE", "0")))

_metar_cache: Dict[str, Dict[str, Any]] = {}
_metar_cache_ts: Dict[str, float] = {}


def _now() -> float:
    return time.time()


def get_metar(icao: str) -> Optional[Dict[str, Any]]:
    """Get METAR for ICAO code, with TTL caching.

    Returns parsed JSON-like dict or None.
    """
    if not icao:
        return None
    key = icao.upper()

    # Check cache
    ts = _metar_cache_ts.get(key)
    if ts and (_now() - ts) < CACHE_TTL:
        return _metar_cache.get(key)

    if REPLAY_MODE:
        logger.debug("Replay mode METAR: returning None for %s", key)
        return None

    # Use NOAA AviationWeather.gov METAR retrieval (simple text response)
    try:
        url = f"https://tgftp.nws.noaa.gov/data/observations/metar/stations/{key}.TXT"
        r = requests.get(url, timeout=5)
        if r.status_code != 200:
            logger.warning("METAR fetch non-200 %s for %s", r.status_code, key)
            return None
        text = r.text.strip()
        # Store raw text; parsing can be added as needed
        payload = {"raw": text}
        _metar_cache[key] = payload
        _metar_cache_ts[key] = _now()
        return payload
    except Exception as e:
        logger.warning("METAR fetch failed for %s: %s", key, e)
        return None


def clear_cache():
    _metar_cache.clear()
    _metar_cache_ts.clear()
