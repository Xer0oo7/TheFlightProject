"""Utility functions for geographic calculations."""

import math
from typing import Tuple


def great_circle_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate great-circle distance between two points on Earth.

    Args:
        lat1: Latitude of point 1 (degrees)
        lon1: Longitude of point 1 (degrees)
        lat2: Latitude of point 2 (degrees)
        lon2: Longitude of point 2 (degrees)

    Returns:
        Distance in kilometers
    """
    # Earth radius in kilometers
    R = 6371.0

    # Convert to radians
    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = math.radians(lat2)
    lon2_rad = math.radians(lon2)

    # Differences
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad

    # Haversine formula
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2) ** 2
    c = 2 * math.asin(math.sqrt(a))

    return R * c


def haversine_distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Great-circle distance in meters between two points.

    Args:
        lat1, lon1, lat2, lon2: coordinates in degrees

    Returns:
        Distance in meters
    """
    return great_circle_distance(lat1, lon1, lat2, lon2) * 1000.0


def heading_difference(heading1: float, heading2: float) -> float:
    """
    Calculate smallest angle difference between two headings.

    Args:
        heading1: Heading 1 (degrees, 0-360)
        heading2: Heading 2 (degrees, 0-360)

    Returns:
        Smallest angle difference in degrees (0-180)
    """
    diff = abs(heading1 - heading2)

    # Get the smaller angle
    if diff > 180:
        diff = 360 - diff

    return diff


def bearing(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate bearing from point 1 to point 2.

    Args:
        lat1: Latitude of point 1 (degrees)
        lon1: Longitude of point 1 (degrees)
        lat2: Latitude of point 2 (degrees)
        lon2: Longitude of point 2 (degrees)

    Returns:
        Bearing in degrees (0-360, where 0 is North)
    """
    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = math.radians(lat2)
    lon2_rad = math.radians(lon2)

    dlon = lon2_rad - lon1_rad

    y = math.sin(dlon) * math.cos(lat2_rad)
    x = math.cos(lat1_rad) * math.sin(lat2_rad) - math.sin(lat1_rad) * math.cos(lat2_rad) * math.cos(dlon)

    bearing_rad = math.atan2(y, x)
    bearing_deg = (math.degrees(bearing_rad) + 360) % 360

    return bearing_deg


def is_converging(lat1: float, lon1: float, heading1: float,
                 lat2: float, lon2: float, heading2: float) -> bool:
    """
    Check if two flights are converging (moving toward each other).

    Args:
        lat1, lon1: Position of flight 1
        heading1: Heading of flight 1
        lat2, lon2: Position of flight 2
        heading2: Heading of flight 2

    Returns:
        True if flights appear to be converging
    """
    # Calculate bearing from 1 to 2
    bearing_1_to_2 = bearing(lat1, lon1, lat2, lon2)

    # Calculate bearing from 2 to 1
    bearing_2_to_1 = bearing(lat2, lon2, lat1, lon1)

    # Check if headings are roughly toward each other
    # Allow 45 degree tolerance
    heading_diff_1 = abs(heading1 - bearing_1_to_2)
    heading_diff_2 = abs(heading2 - bearing_2_to_1)

    if heading_diff_1 > 180:
        heading_diff_1 = 360 - heading_diff_1
    if heading_diff_2 > 180:
        heading_diff_2 = 360 - heading_diff_2

    converging = heading_diff_1 < 45 and heading_diff_2 < 45

    return converging


def project_position(lat: float, lon: float, speed_m_s: float, heading_deg: float, dt_seconds: float) -> tuple[float, float]:
    """
    Project a position forward by dt_seconds given speed and heading.

    This uses a simple equirectangular approximation for small dt distances.

    Args:
        lat, lon: current position in degrees
        speed_m_s: ground speed in m/s
        heading_deg: track in degrees (0=N)
        dt_seconds: seconds to project forward

    Returns:
        (lat2, lon2) projected coordinates in degrees
    """
    # Distance to travel in meters
    d = max(0.0, float(speed_m_s or 0.0)) * max(0.0, float(dt_seconds or 0.0))

    # Convert heading to radians, where 0 = north
    theta = math.radians((90.0 - (heading_deg or 0.0)) % 360)

    # Earth radius
    R = 6371000.0

    lat1 = math.radians(lat)
    lon1 = math.radians(lon)

    lat2 = math.asin(math.sin(lat1) * math.cos(d / R) + math.cos(lat1) * math.sin(d / R) * math.cos(theta))
    lon2 = lon1 + math.atan2(math.sin(theta) * math.sin(d / R) * math.cos(lat1), math.cos(d / R) - math.sin(lat1) * math.sin(lat2))

    return (math.degrees(lat2), math.degrees(lon2))


def compute_tcpa(p1: tuple[float, float], v1: tuple[float, float], p2: tuple[float, float], v2: tuple[float, float]) -> tuple[float, float]:
    """
    Compute time to closest point of approach (TCPA) and distance at CPA.

    Positions p1,p2 are (x,y) in meters in a local Euclidean approximation (e.g., convert lat/lon to meters).
    Velocities v1,v2 are (vx,vy) in m/s.

    Returns:
        (tcpa_seconds, distance_at_tcpa_m)

    Notes:
        This uses analytic solution of two linear trajectories.
    """
    import numpy as _np

    p1v = _np.array(p1, dtype=float)
    p2v = _np.array(p2, dtype=float)
    v1v = _np.array(v1, dtype=float)
    v2v = _np.array(v2, dtype=float)

    dv = v1v - v2v
    dp = p1v - p2v

    dv2 = _np.dot(dv, dv)
    if dv2 == 0:
        # Parallel same speed
        tcpa = 0.0
    else:
        tcpa = -_np.dot(dp, dv) / dv2

    # clamp tcpa to future only (could be negative if past CPA)
    if tcpa < 0:
        tcpa = 0.0

    pos1_at = p1v + v1v * tcpa
    pos2_at = p2v + v2v * tcpa
    dist = float(_np.linalg.norm(pos1_at - pos2_at))

    return float(tcpa), float(dist)
