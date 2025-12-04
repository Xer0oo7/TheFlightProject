"""Airport utilities: load small airport list and nearest-airport lookup.

This module attempts to load `sample_data/airports.csv` (OurAirports format).
If not present, it falls back to a tiny built-in list of airports.
"""
from typing import Optional, Tuple, Iterable, List
import os
import csv
import math

from src.utils.geo import haversine_distance_m

_BUILTIN_AIRPORTS = [
    {"icao": "EGLL", "name": "London Heathrow", "lat": 51.4706, "lon": -0.4619},
    {"icao": "EGKK", "name": "London Gatwick", "lat": 51.1537, "lon": -0.1821},
    {"icao": "KJFK", "name": "John F Kennedy Intl", "lat": 40.6413, "lon": -73.7781},
]


def load_airports(path: Optional[str] = None) -> List[dict]:
    path = path or os.path.join(os.getcwd(), "sample_data", "airports.csv")
    airports = []
    if os.path.exists(path):
        try:
            with open(path, newline='', encoding='utf-8') as fh:
                rdr = csv.DictReader(fh)
                for r in rdr:
                    # try to be permissive about field names
                    icao = r.get('ident') or r.get('icao') or r.get('id')
                    lat = r.get('latitude_deg') or r.get('lat') or r.get('Latitude')
                    lon = r.get('longitude_deg') or r.get('lon') or r.get('Longitude')
                    if not icao or not lat or not lon:
                        continue
                    airports.append({"icao": icao, "name": r.get('name', ''), "lat": float(lat), "lon": float(lon)})
            if airports:
                return airports
        except Exception:
            pass

    # fallback
    return _BUILTIN_AIRPORTS.copy()


def nearest_airport(lat: float, lon: float, airports: Optional[Iterable[dict]] = None) -> Tuple[str, float]:
    """Return (icao, distance_m) of nearest airport to lat/lon.
    """
    airports = list(airports or load_airports())
    best = None
    bestd = float('inf')
    for a in airports:
        d = haversine_distance_m(lat, lon, a['lat'], a['lon'])
        if d < bestd:
            bestd = d
            best = a
    return best['icao'], bestd
