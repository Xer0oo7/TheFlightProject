"""H3 helper utilities with a lightweight fallback.

These helpers try to import the `h3` library (h3-py). If unavailable,
they fall back to a simple lat/lon grid (coarse) for grouping points.

Functions provided:
 - latlon_to_h3(lat, lon, res)
 - h3_neighbors(index, k=1)
 - group_points_by_h3(points, res)

Points are tuples (id, lat, lon) and grouping returns a dict index -> list[point]
"""
from typing import Iterable, List, Tuple, Dict

try:
    import h3
    _H3_AVAILABLE = True
except Exception:
    h3 = None
    _H3_AVAILABLE = False


def latlon_to_h3(lat: float, lon: float, res: int = 6) -> str:
    """Return h3 index for (lat, lon) at resolution `res`.

    If h3 is unavailable, return a coarse string key based on rounded lat/lon.
    """
    if _H3_AVAILABLE:
        return h3.geo_to_h3(lat, lon, res)
    # fallback: quantize degrees (approx); resolution -> decimal places
    decimals = max(0, min(6, int(res)))
    return f"{round(lat, decimals)}:{round(lon, decimals)}"


def h3_neighbors(index: str, k: int = 1) -> List[str]:
    """Return a list of neighbor indices up to k rings.

    For fallback, return the index itself (no neighbors).
    """
    if _H3_AVAILABLE:
        rings = h3.k_ring(index, k)
        return list(rings)
    return [index]


def group_points_by_h3(points: Iterable[Tuple[str, float, float]], res: int = 6) -> Dict[str, List[Tuple[str, float, float]]]:
    """Group iterable of points (id, lat, lon) by H3 index.

    Returns a mapping index -> list of points.
    """
    groups: Dict[str, List[Tuple[str, float, float]]] = {}
    for pid, lat, lon in points:
        idx = latlon_to_h3(lat, lon, res)
        groups.setdefault(idx, []).append((pid, lat, lon))
    return groups


def candidate_pairs_from_groups(groups: Dict[str, List[Tuple[str, float, float]]], max_pairs_per_group: int = 1000):
    """Yield candidate pairs (id1, id2) from grouped points.

    This is a simple combinatorial generator that limits pairs per group.
    """
    for idx, pts in groups.items():
        n = len(pts)
        if n < 2:
            continue
        # cap combinatoric explosion
        limit = min(n * (n - 1) // 2, max_pairs_per_group)
        count = 0
        for i in range(n):
            for j in range(i + 1, n):
                yield (pts[i][0], pts[j][0])
                count += 1
                if count >= limit:
                    break
            if count >= limit:
                break
