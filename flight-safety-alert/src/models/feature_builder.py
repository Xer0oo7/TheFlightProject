"""Build pairwise features for candidate pairs.

Features implemented (approx):
- distance_m: current great-circle distance in meters
- delta_altitude_m: difference in baro altitude (meters)
- delta_speed_m_s: difference in ground speed
- heading_diff_deg: smallest angular difference between headings
- tcpa_s: time to closest point of approach (seconds) (approx linear)
- cpa_distance_m: distance at CPA (meters)
"""
from typing import Dict, Tuple, List, Any
import math
import numpy as np

from src.utils.geo import haversine_distance_m, project_position, compute_tcpa


def _heading_diff(a: float, b: float) -> float:
    """Return minimal absolute heading difference in degrees."""
    if a is None or b is None:
        return 0.0
    d = abs((a - b + 180) % 360 - 180)
    return float(d)


def _to_xy_m(lat: float, lon: float, ref_lat: float) -> Tuple[float, float]:
    """Convert lat/lon to approximate local meters (equirectangular) using ref latitude."""
    # degrees to meters approx
    deg_lat_m = 111132.92 - 559.82 * math.cos(2 * math.radians(ref_lat)) + 1.175 * math.cos(4 * math.radians(ref_lat))
    deg_lon_m = 111412.84 * math.cos(math.radians(ref_lat)) - 93.5 * math.cos(3 * math.radians(ref_lat))
    x = lon * deg_lon_m
    y = lat * deg_lat_m
    return x, y


def build_pair_features(pair: Tuple[str, str], enriched: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    """Build feature dict for a pair of enriched states.

    enriched: mapping id -> enriched dict (as produced by ingest_worker.enrich_state)
    pair: (id1, id2)
    """
    id1, id2 = pair
    a = enriched.get(id1)
    b = enriched.get(id2)
    if a is None or b is None:
        raise KeyError("missing enriched states for pair")

    lat1, lon1 = float(a.get('lat', 0.0)), float(a.get('lon', 0.0))
    lat2, lon2 = float(b.get('lat', 0.0)), float(b.get('lon', 0.0))
    dist = haversine_distance_m(lat1, lon1, lat2, lon2)

    alt1 = a.get('baro_altitude') or 0.0
    alt2 = b.get('baro_altitude') or 0.0
    d_alt = float((alt1 or 0.0) - (alt2 or 0.0))

    v1 = a.get('velocity') or 0.0
    v2 = b.get('velocity') or 0.0
    d_speed = float((v1 or 0.0) - (v2 or 0.0))

    heading1 = a.get('heading') or 0.0
    heading2 = b.get('heading') or 0.0
    hdg_diff = _heading_diff(heading1, heading2)

    # approximate velocities in local meters/sec for TCPA calculation
    ref_lat = (lat1 + lat2) / 2.0
    x1, y1 = _to_xy_m(lat1, lon1, ref_lat)
    x2, y2 = _to_xy_m(lat2, lon2, ref_lat)

    # convert scalar speed and heading to vx,vy
    def v_components(speed, heading_deg):
        theta = math.radians((90.0 - (heading_deg or 0.0)) % 360)
        vx = speed * math.cos(theta)
        vy = speed * math.sin(theta)
        return vx, vy

    vx1, vy1 = v_components(v1, heading1)
    vx2, vy2 = v_components(v2, heading2)

    tcpa_s, cpa_dist_m = compute_tcpa((x1, y1), (vx1, vy1), (x2, y2), (vx2, vy2))

    features = {
        "id1": id1,
        "id2": id2,
        "distance_m": float(dist),
        "delta_alt_m": float(d_alt),
        "delta_speed_m_s": float(d_speed),
        "heading_diff_deg": float(hdg_diff),
        "tcpa_s": float(tcpa_s),
        "cpa_distance_m": float(cpa_dist_m),
    }

    return features


def vectorize_features(rows: List[Dict[str, Any]]) -> Any:
    """Convert list of feature dicts to a numpy 2D array suitable for model input.

    Order: distance_m, delta_alt_m, delta_speed_m_s, heading_diff_deg, tcpa_s, cpa_distance_m
    """
    X = []
    for r in rows:
        X.append([
            float(r.get('distance_m', 0.0)),
            float(r.get('delta_alt_m', 0.0)),
            float(r.get('delta_speed_m_s', 0.0)),
            float(r.get('heading_diff_deg', 0.0)),
            float(r.get('tcpa_s', 0.0)),
            float(r.get('cpa_distance_m', 0.0)),
        ])
    return np.array(X, dtype=float)
