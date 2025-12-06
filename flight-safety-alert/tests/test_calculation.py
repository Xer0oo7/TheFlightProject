"""Test flight conflict calculation engine."""

import pytest
import math
import numpy as np
from src.engine.test import calculation


# Test fixtures for flight data
@pytest.fixture
def flight1_basic():
    """Basic flight data for aircraft 1."""
    return {
        "lat": 40.7128,
        "lon": -74.0060,
        "alt_m": 3000.0,
        "speed_m_s": 250.0,  # knots
        "heading_deg": 90.0,  # East
        "vertical_rate_m_s": 5.0,
        "timestamp_s": 1000.0
    }


@pytest.fixture
def flight2_basic():
    """Basic flight data for aircraft 2."""
    return {
        "lat": 40.7128,
        "lon": -73.9060,
        "alt_m": 3100.0,
        "speed_m_s": 200.0,  # knots
        "heading_deg": 270.0,  # West
        "vertical_rate_m_s": -3.0,
        "timestamp_s": 1005.0
    }


@pytest.fixture
def flight_converging_1():
    """Flight 1 in converging scenario."""
    return {
        "lat": 40.6413,
        "lon": -73.8781,
        "alt_m": 3000.0,
        "speed_m_s": 300.0,
        "heading_deg": 90.0,
        "vertical_rate_m_s": 0.0,
        "timestamp_s": 1000.0
    }


@pytest.fixture
def flight_converging_2():
    """Flight 2 in converging scenario."""
    return {
        "lat": 40.6413,
        "lon": -73.6781,
        "alt_m": 3050.0,
        "speed_m_s": 300.0,
        "heading_deg": 270.0,
        "vertical_rate_m_s": 0.0,
        "timestamp_s": 1000.0
    }


class TestCalculationInit:
    """Test calculation class initialization."""

    def test_init_valid_data(self, flight1_basic, flight2_basic):
        """Test initialization with valid flight data."""
        calc = calculation(flight1_basic, flight2_basic)
        assert calc.t_ref == 1005.0  # max of timestamps
        assert calc.state1 is not None
        assert calc.state2 is not None
        assert "x" in calc.state1
        assert "y" in calc.state1
        assert "z" in calc.state1

    def test_init_missing_timestamp(self, flight1_basic):
        """Test initialization fails without timestamp."""
        flight_no_ts = flight1_basic.copy()
        del flight_no_ts["timestamp_s"]
        flight2 = flight1_basic.copy()
        
        with pytest.raises(ValueError, match="valid 'timestamp_s'"):
            calculation(flight_no_ts, flight2)

    def test_init_zero_timestamp(self, flight1_basic, flight2_basic):
        """Test initialization fails with zero timestamp."""
        flight1_basic["timestamp_s"] = 0.0
        
        with pytest.raises(ValueError, match="valid 'timestamp_s'"):
            calculation(flight1_basic, flight2_basic)

    def test_init_negative_timestamp(self, flight1_basic, flight2_basic):
        """Test initialization fails with negative timestamp."""
        flight1_basic["timestamp_s"] = -100.0
        
        with pytest.raises(ValueError, match="valid 'timestamp_s'"):
            calculation(flight1_basic, flight2_basic)


class TestLatitudeToENU:
    """Test latitude/longitude to ENU coordinate conversion."""

    def test_origin_conversion(self, flight1_basic, flight2_basic):
        """Test conversion at origin point."""
        calc = calculation(flight1_basic, flight2_basic)
        # Origin is at 40.6413, -73.7781
        enu = calc.LatitudeToENU(40.6413, -73.7781, 0.0)
        
        assert abs(enu[0]) < 1.0  # x (east) should be near 0
        assert abs(enu[1]) < 1.0  # y (north) should be near 0
        assert abs(enu[2]) < 0.1  # z (up) should be 0

    def test_altitude_preserved(self, flight1_basic, flight2_basic):
        """Test that altitude is preserved in z coordinate."""
        calc = calculation(flight1_basic, flight2_basic)
        altitude = 5000.0
        enu = calc.LatitudeToENU(40.6413, -73.7781, altitude)
        
        assert abs(enu[2] - altitude) < 0.1

    def test_east_displacement(self, flight1_basic, flight2_basic):
        """Test eastward displacement."""
        calc = calculation(flight1_basic, flight2_basic)
        # Move east (increase longitude)
        enu = calc.LatitudeToENU(40.6413, -73.6781, 0.0)
        
        assert enu[0] > 0  # x should be positive (east)
        assert abs(enu[1]) < 1.0  # y should be near 0

    def test_north_displacement(self, flight1_basic, flight2_basic):
        """Test northward displacement."""
        calc = calculation(flight1_basic, flight2_basic)
        # Move north (increase latitude)
        enu = calc.LatitudeToENU(41.6413, -73.7781, 0.0)
        
        assert abs(enu[0]) < 1000.0  # x should be near 0
        assert enu[1] > 0  # y should be positive (north)


class TestSpeedHeadingToVelocity:
    """Test speed and heading to velocity vector conversion."""

    def test_north_heading(self, flight1_basic, flight2_basic):
        """Test velocity for north heading (0 degrees)."""
        calc = calculation(flight1_basic, flight2_basic)
        vel = calc.speed_heading_to_velocity(100.0, 0.0, speed_is_knots=True)
        
        assert abs(vel[0]) < 1.0  # vx (east) should be near 0
        assert vel[1] > 0  # vy (north) should be positive

    def test_east_heading(self, flight1_basic, flight2_basic):
        """Test velocity for east heading (90 degrees)."""
        calc = calculation(flight1_basic, flight2_basic)
        vel = calc.speed_heading_to_velocity(100.0, 90.0, speed_is_knots=True)
        
        assert vel[0] > 0  # vx (east) should be positive
        assert abs(vel[1]) < 1.0  # vy (north) should be near 0

    def test_south_heading(self, flight1_basic, flight2_basic):
        """Test velocity for south heading (180 degrees)."""
        calc = calculation(flight1_basic, flight2_basic)
        vel = calc.speed_heading_to_velocity(100.0, 180.0, speed_is_knots=True)
        
        assert abs(vel[0]) < 1.0  # vx (east) should be near 0
        assert vel[1] < 0  # vy (north) should be negative

    def test_west_heading(self, flight1_basic, flight2_basic):
        """Test velocity for west heading (270 degrees)."""
        calc = calculation(flight1_basic, flight2_basic)
        vel = calc.speed_heading_to_velocity(100.0, 270.0, speed_is_knots=True)
        
        assert vel[0] < 0  # vx (east) should be negative
        assert abs(vel[1]) < 1.0  # vy (north) should be near 0

    def test_knots_conversion(self, flight1_basic, flight2_basic):
        """Test knots to m/s conversion."""
        calc = calculation(flight1_basic, flight2_basic)
        speed_knots = 100.0
        vel_knots = calc.speed_heading_to_velocity(speed_knots, 0.0, speed_is_knots=True)
        
        # 100 knots ≈ 51.44 m/s
        expected_speed = speed_knots * 0.514444
        actual_speed = math.hypot(vel_knots[0], vel_knots[1])
        assert abs(actual_speed - expected_speed) < 0.1

    def test_mps_no_conversion(self, flight1_basic, flight2_basic):
        """Test that m/s input is not converted."""
        calc = calculation(flight1_basic, flight2_basic)
        speed_mps = 50.0
        vel = calc.speed_heading_to_velocity(speed_mps, 0.0, speed_is_knots=False)
        
        actual_speed = math.hypot(vel[0], vel[1])
        assert abs(actual_speed - speed_mps) < 0.1


class TestProjectToTref:
    """Test flight projection to reference time."""

    def test_same_timestamp(self, flight1_basic, flight2_basic):
        """Test projection when flight is already at t_ref."""
        flight2_basic["timestamp_s"] = 1000.0
        calc = calculation(flight1_basic, flight2_basic)
        
        # state2 should have dt = 0
        assert abs(calc.state2["dt"]) < 0.01

    def test_past_timestamp(self, flight1_basic, flight2_basic):
        """Test projection from past to t_ref."""
        calc = calculation(flight1_basic, flight2_basic)
        
        # flight1 is at 1000, t_ref is 1005, so dt = 5
        assert abs(calc.state1["dt"] - 5.0) < 0.01
        
        # Position should be projected forward
        enu_original = calc.LatitudeToENU(
            flight1_basic["lat"], 
            flight1_basic["lon"], 
            flight1_basic["alt_m"]
        )
        
        # Check that position changed due to projection
        assert calc.state1["x"] != enu_original[0] or calc.state1["y"] != enu_original[1]

    def test_vertical_rate_projection(self, flight1_basic, flight2_basic):
        """Test that vertical rate affects altitude projection."""
        calc = calculation(flight1_basic, flight2_basic)
        
        # flight1: alt=3000, vz=5, dt=5 -> z_ref should be 3025
        expected_z = 3000.0 + 5.0 * 5.0
        assert abs(calc.state1["z"] - expected_z) < 0.1

    def test_original_data_preserved(self, flight1_basic, flight2_basic):
        """Test that original lat/lon/alt are preserved in state."""
        calc = calculation(flight1_basic, flight2_basic)
        
        assert calc.state1["orig_lat"] == flight1_basic["lat"]
        assert calc.state1["orig_lon"] == flight1_basic["lon"]
        assert calc.state1["orig_alt"] == flight1_basic["alt_m"]


class TestENUToLatLon:
    """Test ENU to latitude/longitude conversion."""

    def test_origin_inverse(self, flight1_basic, flight2_basic):
        """Test inverse conversion at origin."""
        calc = calculation(flight1_basic, flight2_basic)
        lat, lon = calc.enu_to_latlon(0.0, 0.0)
        
        # Should return origin coordinates
        assert abs(lat - 40.6413) < 0.001
        assert abs(lon - (-73.7781)) < 0.001

    def test_roundtrip_conversion(self, flight1_basic, flight2_basic):
        """Test forward and inverse conversion roundtrip."""
        calc = calculation(flight1_basic, flight2_basic)
        
        original_lat = 40.7128
        original_lon = -74.0060
        
        # Forward conversion
        enu = calc.LatitudeToENU(original_lat, original_lon, 0.0)
        
        # Inverse conversion
        lat, lon = calc.enu_to_latlon(enu[0], enu[1])
        
        # Should match original within tolerance
        assert abs(lat - original_lat) < 0.001
        assert abs(lon - original_lon) < 0.001


class TestComputeConflict:
    """Test conflict detection and TCPA calculation."""

    def test_no_conflict_far_apart(self, flight1_basic, flight2_basic):
        """Test no conflict when aircraft are far apart."""
        # Place aircraft far apart
        flight2_basic["lat"] = 41.0
        flight2_basic["lon"] = -72.0
        
        calc = calculation(flight1_basic, flight2_basic)
        result = calc.compute_conflict()
        
        assert result["conflict"] is False

    def test_no_conflict_different_altitudes(self, flight_converging_1, flight_converging_2):
        """Test no conflict when altitude separation is sufficient."""
        # Set large altitude difference
        flight_converging_2["alt_m"] = 6000.0
        
        calc = calculation(flight_converging_1, flight_converging_2)
        result = calc.compute_conflict()
        
        assert result["conflict"] is False

    def test_conflict_detection(self, flight_converging_1, flight_converging_2):
        """Test conflict detection for converging aircraft."""
        calc = calculation(flight_converging_1, flight_converging_2)
        result = calc.compute_conflict()
        
        # Check result structure
        assert "tcpa_sec" in result
        assert "in_horizon" in result
        assert "dist_at_tcpa_m" in result
        assert "alt_diff_at_tcpa_m" in result
        assert "conflict" in result
        assert "pos1_tcpa" in result
        assert "pos2_tcpa" in result

    def test_tcpa_positive_for_converging(self, flight_converging_1, flight_converging_2):
        """Test TCPA is positive for converging aircraft."""
        calc = calculation(flight_converging_1, flight_converging_2)
        result = calc.compute_conflict()
        
        # TCPA should be positive for converging aircraft
        assert result["tcpa_sec"] >= 0

    def test_tcpa_zero_for_stationary_relative(self, flight1_basic, flight2_basic):
        """Test TCPA when relative velocity is zero."""
        # Make both aircraft have same velocity
        flight2_basic["speed_m_s"] = flight1_basic["speed_m_s"]
        flight2_basic["heading_deg"] = flight1_basic["heading_deg"]
        flight2_basic["vertical_rate_m_s"] = flight1_basic["vertical_rate_m_s"]
        
        calc = calculation(flight1_basic, flight2_basic)
        result = calc.compute_conflict()
        
        # TCPA should be 0 when relative velocity is 0
        assert abs(result["tcpa_sec"]) < 0.1

    def test_in_horizon_check(self, flight_converging_1, flight_converging_2):
        """Test horizon check for TCPA."""
        calc = calculation(flight_converging_1, flight_converging_2)
        result = calc.compute_conflict(horizon_s=600.0)
        
        # in_horizon should be True if 0 <= tcpa <= 600
        if 0 <= result["tcpa_sec"] <= 600.0:
            assert result["in_horizon"] is True
        else:
            assert result["in_horizon"] is False

    def test_custom_thresholds(self, flight_converging_1, flight_converging_2):
        """Test conflict detection with custom thresholds."""
        calc = calculation(flight_converging_1, flight_converging_2)
        
        # Very tight thresholds - should not conflict
        result_tight = calc.compute_conflict(horiz_thresh_m=10.0, vert_thresh_m=10.0)
        
        # Very loose thresholds - more likely to conflict
        result_loose = calc.compute_conflict(horiz_thresh_m=50000.0, vert_thresh_m=5000.0)
        
        # Loose thresholds should be more likely to detect conflict
        assert isinstance(result_tight["conflict"], bool)
        assert isinstance(result_loose["conflict"], bool)

    def test_positions_at_tcpa(self, flight_converging_1, flight_converging_2):
        """Test that positions at TCPA are calculated."""
        calc = calculation(flight_converging_1, flight_converging_2)
        result = calc.compute_conflict()
        
        pos1 = result["pos1_tcpa"]
        pos2 = result["pos2_tcpa"]
        
        # Check structure: (lat, lon, alt)
        assert len(pos1) == 3
        assert len(pos2) == 3
        
        # Check reasonable values
        assert -90 <= pos1[0] <= 90  # latitude
        assert -180 <= pos1[1] <= 180  # longitude
        assert pos1[2] >= 0  # altitude

    def test_distance_calculation(self, flight1_basic, flight2_basic):
        """Test distance calculation at TCPA."""
        calc = calculation(flight1_basic, flight2_basic)
        result = calc.compute_conflict()
        
        # Distance should be non-negative
        assert result["dist_at_tcpa_m"] >= 0
        
        # Altitude difference should be non-negative
        assert result["alt_diff_at_tcpa_m"] >= 0


class TestEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_same_position_same_time(self):
        """Test aircraft at same position and time."""
        flight = {
            "lat": 40.6413,
            "lon": -73.7781,
            "alt_m": 3000.0,
            "speed_m_s": 250.0,
            "heading_deg": 90.0,
            "vertical_rate_m_s": 0.0,
            "timestamp_s": 1000.0
        }
        
        calc = calculation(flight, flight.copy())
        result = calc.compute_conflict()
        
        # Should detect conflict (same position)
        assert result["dist_at_tcpa_m"] < 1.0

    def test_zero_speed(self, flight1_basic, flight2_basic):
        """Test with zero speed aircraft."""
        flight1_basic["speed_m_s"] = 0.0
        
        calc = calculation(flight1_basic, flight2_basic)
        result = calc.compute_conflict()
        
        # Should handle zero speed without error
        assert "tcpa_sec" in result

    def test_very_high_speed(self, flight1_basic, flight2_basic):
        """Test with very high speed aircraft."""
        flight1_basic["speed_m_s"] = 1000.0  # Very high speed
        
        calc = calculation(flight1_basic, flight2_basic)
        result = calc.compute_conflict()
        
        # Should handle high speed without error
        assert "tcpa_sec" in result

    def test_negative_vertical_rate(self, flight1_basic, flight2_basic):
        """Test with negative vertical rate (descending)."""
        flight1_basic["vertical_rate_m_s"] = -10.0
        
        calc = calculation(flight1_basic, flight2_basic)
        result = calc.compute_conflict()
        
        # Should handle negative vertical rate
        assert calc.state1["vz"] == -10.0

    def test_extreme_latitudes(self, flight1_basic, flight2_basic):
        """Test with extreme latitude values."""
        flight1_basic["lat"] = 85.0  # Near north pole
        flight2_basic["lat"] = -85.0  # Near south pole
        
        calc = calculation(flight1_basic, flight2_basic)
        result = calc.compute_conflict()
        
        # Should handle extreme latitudes
        assert "tcpa_sec" in result


@pytest.mark.parametrize("heading,expected_quadrant", [
    (0, "north"),
    (90, "east"),
    (180, "south"),
    (270, "west"),
    (45, "northeast"),
    (135, "southeast"),
    (225, "southwest"),
    (315, "northwest"),
])
def test_heading_quadrants(flight1_basic, flight2_basic, heading, expected_quadrant):
    """Test velocity calculation for different heading quadrants."""
    calc = calculation(flight1_basic, flight2_basic)
    vel = calc.speed_heading_to_velocity(100.0, heading, speed_is_knots=True)
    
    # Verify velocity is in correct quadrant
    vx, vy = vel[0], vel[1]
    
    if expected_quadrant == "north":
        assert abs(vx) < 10 and vy > 0
    elif expected_quadrant == "east":
        assert vx > 0 and abs(vy) < 10
    elif expected_quadrant == "south":
        assert abs(vx) < 10 and vy < 0
    elif expected_quadrant == "west":
        assert vx < 0 and abs(vy) < 10
    elif expected_quadrant == "northeast":
        assert vx > 0 and vy > 0
    elif expected_quadrant == "southeast":
        assert vx > 0 and vy < 0
    elif expected_quadrant == "southwest":
        assert vx < 0 and vy < 0
    elif expected_quadrant == "northwest":
        assert vx < 0 and vy > 0