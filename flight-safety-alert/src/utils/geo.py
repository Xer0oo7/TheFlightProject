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
