"""Test preprocessing functions."""

import pytest
import numpy as np
from src.data.preprocess import (
    extract_features,
    estimate_time_to_conflict,
    preprocess_flight_pair,
    generate_synthetic_training_data
)


@pytest.fixture
def flight_pair():
    """Fixture with test flight pair."""
    f1 = {
        "lat": 40.7128,
        "lon": -74.0060,
        "alt_m": 10668,
        "speed_m_s": 250.0,
        "heading": 180.0,
        "timestamp_iso": "2025-12-03T10:30:00Z"
    }

    f2 = {
        "lat": 40.7200,
        "lon": -74.0100,
        "alt_m": 10700,
        "speed_m_s": 240.0,
        "heading": 270.0,
        "timestamp_iso": "2025-12-03T10:30:00Z"
    }

    return f1, f2


def test_extract_features(flight_pair):
    """Test feature extraction."""
    f1, f2 = flight_pair
    features = extract_features(f1, f2)

    assert len(features) == 5
    assert all(isinstance(f, (int, float)) for f in features)
    assert features[0] > 0  # Distance should be positive
    assert features[1] >= 0  # Altitude diff should be non-negative
    assert features[2] >= 0  # Speed diff should be non-negative


def test_time_to_conflict():
    """Test time-to-conflict estimation."""
    # Same location, moving toward each other
    ttc = estimate_time_to_conflict(40.0, -74.0, 40.0, -74.0, 200, 200, 0, 180)
    assert 0 <= ttc <= 1800

    # Far apart, slow movement
    ttc = estimate_time_to_conflict(40.0, -74.0, 45.0, -70.0, 50, 50, 0, 0)
    assert 0 <= ttc <= 1800


def test_generate_synthetic_data():
    """Test synthetic data generation."""
    df = generate_synthetic_training_data(n_samples=50)

    assert len(df) == 50
    assert "lat1" in df.columns
    assert "close_approach" in df.columns
    assert df["close_approach"].isin([0, 1]).all()


def test_feature_bounds():
    """Test that features are within reasonable bounds."""
    # Create test flights at known positions
    f1 = {
        "lat": 0.0,
        "lon": 0.0,
        "alt_m": 5000,
        "speed_m_s": 200,
        "heading": 0,
        "timestamp_iso": "2025-12-03T10:30:00Z"
    }

    f2 = {
        "lat": 0.1,
        "lon": 0.1,
        "alt_m": 5000,
        "speed_m_s": 200,
        "heading": 0,
        "timestamp_iso": "2025-12-03T10:30:00Z"
    }

    features = extract_features(f1, f2)

    assert 0 < features[0] < 50  # Distance should be reasonable
    assert features[1] == 0  # Same altitude
    assert features[2] == 0  # Same speed
    assert features[3] == 0  # Same heading
