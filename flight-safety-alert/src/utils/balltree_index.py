"""BallTree neighbor index helpers with a sklearn fallback.

Provides small, testable helpers to build a BallTree over (lat,lon)
and to query neighbor pairs within a given radius (meters).

If scikit-learn is unavailable the module falls back to an O(n^2)
haversine pairwise search (suitable for small replay datasets).
"""
from typing import Iterable, List, Tuple, Sequence, Iterator
import math

import numpy as np

from .geo import haversine_distance_m

EARTH_RADIUS_M = 6371000.0

try:
    from sklearn.neighbors import BallTree
    _SKLEARN_AVAILABLE = True
except Exception:
    BallTree = None
    _SKLEARN_AVAILABLE = False


def _to_radians(coords_deg: Sequence[Sequence[float]]) -> np.ndarray:
    arr = np.asarray(coords_deg, dtype=float)
    return np.radians(arr)


def build_balltree(points: Iterable[Tuple[str, float, float]]):
    """
    Build a BallTree (when available) from points.

    Args:
        points: iterable of (id, lat_deg, lon_deg)

    Returns:
        (tree_or_none, ids_list, coords_rad)

    - If sklearn BallTree is available, `tree_or_none` is a BallTree built
      on coordinates in radians using the 'haversine' metric.
    - Otherwise, `tree_or_none` is None and callers should use the
      fallback query implementation.
    """
    ids: List[str] = []
    coords_deg: List[Tuple[float, float]] = []
    for pid, lat, lon in points:
        ids.append(pid)
        coords_deg.append((lat, lon))

    coords_rad = _to_radians(coords_deg)

    if _SKLEARN_AVAILABLE:
        # BallTree with haversine expects data in radians, shape (n,2)
        tree = BallTree(coords_rad, metric="haversine")
        return tree, ids, coords_rad

    return None, ids, coords_rad


def query_radius_pairs(tree, ids: List[str], coords_rad: np.ndarray, radius_m: float) -> Iterator[Tuple[str, str]]:
    """
    Yield unique unordered id pairs within radius_m of each other.

    Args:
        tree: BallTree or None
        ids: list of ids corresponding to rows in coords_rad
        coords_rad: ndarray of shape (n,2) with lat/lon in radians
        radius_m: radius in meters

    Yields:
        (id_i, id_j) where i < j
    """
    n = len(ids)
    if n == 0:
        return

    if _SKLEARN_AVAILABLE and tree is not None:
        # BallTree query_radius returns indices arrays of neighbors for each point
        ang = float(radius_m) / EARTH_RADIUS_M
        nbrs = tree.query_radius(coords_rad, r=ang)
        for i, neigh in enumerate(nbrs):
            for j in neigh:
                if j <= i:
                    continue
                yield ids[i], ids[j]
        return

    # Fallback O(n^2) pairwise check using haversine_distance_m
    # Convert radians back to degrees for haversine helper
    coords_deg = np.degrees(coords_rad)
    for i in range(n):
        lat1, lon1 = float(coords_deg[i, 0]), float(coords_deg[i, 1])
        for j in range(i + 1, n):
            lat2, lon2 = float(coords_deg[j, 0]), float(coords_deg[j, 1])
            d = haversine_distance_m(lat1, lon1, lat2, lon2)
            if d <= radius_m:
                yield ids[i], ids[j]


def query_neighbors_for_id(tree, ids: List[str], coords_rad: np.ndarray, idx: int, radius_m: float) -> List[str]:
    """Return neighbor ids within radius_m for the point at index `idx`.

    Returns an empty list if index out of range.
    """
    if idx < 0 or idx >= len(ids):
        return []
    if _SKLEARN_AVAILABLE and tree is not None:
        ang = float(radius_m) / EARTH_RADIUS_M
        neigh = tree.query_radius(coords_rad[[idx]], r=ang)[0]
        return [ids[j] for j in neigh if j != idx]

    # fallback
    coords_deg = np.degrees(coords_rad)
    lat1, lon1 = float(coords_deg[idx, 0]), float(coords_deg[idx, 1])
    result: List[str] = []
    for j in range(len(ids)):
        if j == idx:
            continue
        lat2, lon2 = float(coords_deg[j, 0]), float(coords_deg[j, 1])
        if haversine_distance_m(lat1, lon1, lat2, lon2) <= radius_m:
            result.append(ids[j])
    return result
