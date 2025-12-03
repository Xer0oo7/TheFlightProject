"""Test API endpoints."""

import pytest
from fastapi.testclient import TestClient
from src.app.api import app

client = TestClient(app)


def test_root_endpoint():
    """Test root endpoint."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "service" in data
    assert "endpoints" in data


def test_health_endpoint():
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "model_loaded" in data
    assert "database_healthy" in data


def test_predict_endpoint():
    """Test prediction endpoint."""
    payload = {
        "flight_1": {
            "flight_id": "AA123",
            "timestamp_iso": "2025-12-03T10:30:00Z",
            "lat": 40.7128,
            "lon": -74.0060,
            "alt_m": 10668,
            "speed_m_s": 250.0,
            "heading": 180.0
        },
        "flight_2": {
            "flight_id": "UA456",
            "timestamp_iso": "2025-12-03T10:30:00Z",
            "lat": 40.7200,
            "lon": -74.0100,
            "alt_m": 10700,
            "speed_m_s": 240.0,
            "heading": 270.0
        }
    }

    response = client.post("/predict", json=payload)
    assert response.status_code == 200
    data = response.json()

    # Check response structure
    assert "risk_probability" in data
    assert "recommended_action" in data
    assert "flight_1_id" in data
    assert "flight_2_id" in data
    assert "distance_km" in data
    assert "altitude_diff_m" in data

    # Check value ranges
    assert 0 <= data["risk_probability"] <= 1
    assert isinstance(data["recommended_action"], str)


def test_predict_invalid_coordinates():
    """Test prediction with invalid coordinates."""
    payload = {
        "flight_1": {
            "flight_id": "AA123",
            "timestamp_iso": "2025-12-03T10:30:00Z",
            "lat": 91.0,  # Invalid latitude
            "lon": -74.0060,
            "alt_m": 10668,
            "speed_m_s": 250.0,
            "heading": 180.0
        },
        "flight_2": {
            "flight_id": "UA456",
            "timestamp_iso": "2025-12-03T10:30:00Z",
            "lat": 40.7200,
            "lon": -74.0100,
            "alt_m": 10700,
            "speed_m_s": 240.0,
            "heading": 270.0
        }
    }

    response = client.post("/predict", json=payload)
    assert response.status_code == 422  # Validation error


def test_prediction_consistency():
    """Test that same inputs produce same outputs."""
    payload = {
        "flight_1": {
            "flight_id": "AA123",
            "timestamp_iso": "2025-12-03T10:30:00Z",
            "lat": 40.7128,
            "lon": -74.0060,
            "alt_m": 10668,
            "speed_m_s": 250.0,
            "heading": 180.0
        },
        "flight_2": {
            "flight_id": "UA456",
            "timestamp_iso": "2025-12-03T10:30:00Z",
            "lat": 40.7200,
            "lon": -74.0100,
            "alt_m": 10700,
            "speed_m_s": 240.0,
            "heading": 270.0
        }
    }

    response1 = client.post("/predict", json=payload)
    response2 = client.post("/predict", json=payload)

    assert response1.status_code == 200
    assert response2.status_code == 200

    # Predictions should be identical
    data1 = response1.json()
    data2 = response2.json()
    assert data1["risk_probability"] == data2["risk_probability"]
