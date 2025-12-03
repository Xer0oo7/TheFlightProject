"""Test geographic utility functions."""

import pytest
import math
from src.utils.geo import (
    great_circle_distance,
    heading_difference,
    bearing,
    is_converging
)


def test_great_circle_distance():
    """Test great-circle distance calculation."""
    # New York to Los Angeles is approximately 3944 km
    distance = great_circle_distance(40.7128, -74.0060, 34.0522, -118.2437)
    assert 3900 < distance < 4000

    # Same point should be 0
    distance = great_circle_distance(40.7128, -74.0060, 40.7128, -74.0060)
    assert distance < 0.001


def test_heading_difference():
    """Test heading difference calculation."""
    # Same heading
    diff = heading_difference(90, 90)
    assert diff == 0

    # Opposite headings
    diff = heading_difference(0, 180)
    assert diff == 180

    # 45 degree difference
    diff = heading_difference(0, 45)
    assert diff == 45

    # Wrap-around case
    diff = heading_difference(350, 10)
    assert diff == 20


def test_bearing():
    """Test bearing calculation."""
    # North: from 0,0 to 1,0
    b = bearing(0, 0, 1, 0)
    assert 0 <= b < 45 or 315 < b <= 360  # Should be approximately North

    # East: from 0,0 to 0,1
    b = bearing(0, 0, 0, 1)
    assert 45 < b < 135  # Should be approximately East


def test_is_converging():
    """Test convergence detection."""
    # Aircraft at same position with opposite headings
    converging = is_converging(0, 0, 0, 0, 0, 180)
    assert converging

    # Aircraft at same position with same heading
    converging = is_converging(0, 0, 0, 0, 0, 0)
    assert converging

    # Aircraft far apart with same heading
    converging = is_converging(0, 0, 0, 10, 10, 0)
    assert not converging
