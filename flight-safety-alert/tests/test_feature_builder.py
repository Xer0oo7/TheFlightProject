import pytest
from src.models.feature_builder import build_pair_features, vectorize_features


def test_build_and_vectorize():
    enriched = {
        'a': {'lat': 51.5, 'lon': -0.12, 'baro_altitude': 10000, 'velocity': 200, 'heading': 90},
        'b': {'lat': 51.501, 'lon': -0.11, 'baro_altitude': 9800, 'velocity': 210, 'heading': 95},
    }
    pair = ('a', 'b')
    feat = build_pair_features(pair, enriched)
    assert 'distance_m' in feat
    arr = vectorize_features([feat])
    assert arr.shape == (1, 6)
