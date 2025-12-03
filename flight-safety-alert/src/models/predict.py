"""CLI wrapper for model prediction."""

import sys
import logging
import json
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.app.inference import predict_pair

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main():
    """CLI interface for prediction."""
    logger.info("Flight Safety Alert - Prediction CLI")

    # Example flight pair
    flight_1 = {
        "lat": 40.7128,
        "lon": -74.0060,
        "alt_m": 10668,
        "speed_m_s": 250.0,
        "heading": 180.0,
        "timestamp_iso": "2025-12-03T10:30:00Z",
        "flight_id": "AA123"
    }

    flight_2 = {
        "lat": 40.7200,
        "lon": -74.0100,
        "alt_m": 10700,
        "speed_m_s": 240.0,
        "heading": 270.0,
        "timestamp_iso": "2025-12-03T10:30:00Z",
        "flight_id": "UA456"
    }

    logger.info(f"Predicting for flight pair:")
    logger.info(f"  Flight 1: {flight_1['flight_id']}")
    logger.info(f"  Flight 2: {flight_2['flight_id']}")

    risk_prob = predict_pair(flight_1, flight_2)

    logger.info(f"Risk probability: {risk_prob:.4f}")

    if risk_prob > 0.7:
        logger.warning("HIGH RISK - Immediate action required!")
    elif risk_prob > 0.4:
        logger.info("MODERATE RISK - Monitor situation")
    else:
        logger.info("LOW RISK - Safe")

    return True


if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        sys.exit(1)
