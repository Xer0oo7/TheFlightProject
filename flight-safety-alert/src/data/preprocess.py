"""Feature engineering and data preprocessing."""

import logging
from typing import Dict, List, Tuple
import pandas as pd
import numpy as np
from datetime import datetime
from src.utils.geo import great_circle_distance, heading_difference

logger = logging.getLogger(__name__)


def extract_features(flight_1: Dict, flight_2: Dict) -> List[float]:
    """
    Extract features from a pair of flights.

    Features:
    1. Distance (km)
    2. Altitude difference (m)
    3. Speed difference (m/s)
    4. Heading difference (degrees)
    5. Time-to-conflict heuristic

    Args:
        flight_1: Dictionary with lat, lon, alt_m, speed_m_s, heading, timestamp_iso
        flight_2: Dictionary with lat, lon, alt_m, speed_m_s, heading, timestamp_iso

    Returns:
        List of 5 features
    """
    # Distance
    distance_km = great_circle_distance(
        flight_1["lat"], flight_1["lon"],
        flight_2["lat"], flight_2["lon"]
    )

    # Altitude difference
    alt_diff = abs(flight_2["alt_m"] - flight_1["alt_m"])

    # Speed difference
    speed_diff = abs(flight_2["speed_m_s"] - flight_1["speed_m_s"])

    # Heading difference
    heading_diff = heading_difference(flight_1["heading"], flight_2["heading"])

    # Time-to-conflict heuristic
    # Simple model: if both moving toward each other and close, compute estimated collision time
    ttc = estimate_time_to_conflict(
        flight_1["lat"], flight_1["lon"],
        flight_2["lat"], flight_2["lon"],
        flight_1["speed_m_s"], flight_2["speed_m_s"],
        flight_1["heading"], flight_2["heading"]
    )

    features = [distance_km, alt_diff, speed_diff, heading_diff, ttc]

    return features


def estimate_time_to_conflict(
    lat1: float, lon1: float,
    lat2: float, lon2: float,
    speed1: float, speed2: float,
    heading1: float, heading2: float
) -> float:
    """
    Estimate time to conflict (simple heuristic).

    Returns:
        Estimated time to conflict in seconds. Returns 1800 (30 min) if no conflict expected.
    """
    distance_m = great_circle_distance(lat1, lon1, lat2, lon2) * 1000

    # Relative speed (rough approximation)
    relative_speed = (speed1 + speed2) / 2

    if relative_speed < 1:
        return 1800.0  # Very slow, minimal conflict

    time_to_conflict = distance_m / relative_speed

    # Cap at 30 minutes
    return min(time_to_conflict, 1800.0)


def preprocess_flight_pair(row: pd.Series, label_col: str = "close_approach") -> Tuple[List[float], int]:
    """
    Preprocess a single flight pair row from training data.

    Args:
        row: Pandas Series with flight pair data
        label_col: Name of label column

    Returns:
        Tuple of (features, label)
    """
    flight_1 = {
        "lat": row["lat1"],
        "lon": row["lon1"],
        "alt_m": row["alt_m1"],
        "speed_m_s": row["speed_m_s1"],
        "heading": row["heading1"],
        "timestamp_iso": row.get("timestamp_iso1", "")
    }

    flight_2 = {
        "lat": row["lat2"],
        "lon": row["lon2"],
        "alt_m": row["alt_m2"],
        "speed_m_s": row["speed_m_s2"],
        "heading": row["heading2"],
        "timestamp_iso": row.get("timestamp_iso2", "")
    }

    features = extract_features(flight_1, flight_2)
    label = int(row[label_col]) if label_col in row else 0

    return features, label


def preprocess_dataframe(df: pd.DataFrame, label_col: str = "close_approach") -> Tuple[np.ndarray, np.ndarray]:
    """
    Preprocess entire dataframe of flight pairs.

    Args:
        df: DataFrame with flight pair data
        label_col: Name of label column

    Returns:
        Tuple of (X, y) arrays
    """
    features_list = []
    labels_list = []

    for idx, row in df.iterrows():
        try:
            features, label = preprocess_flight_pair(row, label_col)
            features_list.append(features)
            labels_list.append(label)
        except Exception as e:
            logger.warning(f"Error processing row {idx}: {e}")
            continue

    X = np.array(features_list)
    y = np.array(labels_list)

    logger.info(f"Preprocessed {len(X)} samples")
    logger.info(f"Class distribution: {np.bincount(y)}")

    return X, y


def generate_synthetic_training_data(n_samples: int = 100) -> pd.DataFrame:
    """
    Generate synthetic training data for local testing.

    Args:
        n_samples: Number of samples to generate

    Returns:
        DataFrame with synthetic flight pairs
    """
    np.random.seed(42)

    data = {
        "lat1": np.random.uniform(25, 50, n_samples),
        "lon1": np.random.uniform(-125, -65, n_samples),
        "alt_m1": np.random.uniform(5000, 15000, n_samples).astype(int),
        "speed_m_s1": np.random.uniform(200, 300, n_samples),
        "heading1": np.random.uniform(0, 360, n_samples),
        "lat2": np.random.uniform(25, 50, n_samples),
        "lon2": np.random.uniform(-125, -65, n_samples),
        "alt_m2": np.random.uniform(5000, 15000, n_samples).astype(int),
        "speed_m_s2": np.random.uniform(200, 300, n_samples),
        "heading2": np.random.uniform(0, 360, n_samples),
    }

    df = pd.DataFrame(data)

    # Generate synthetic labels (roughly 20% at-risk)
    df["close_approach"] = np.random.choice([0, 1], size=n_samples, p=[0.8, 0.2])

    logger.info(f"Generated {len(df)} synthetic training samples")
    return df
