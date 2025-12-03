"""Flight data fetching and loading utilities."""

import os
import logging
from typing import List, Dict, Optional
import pandas as pd

logger = logging.getLogger(__name__)


class FlightRadar24Client:
    """
    Stub FlightRadar24 API client.

    In production, this would connect to the actual FlightRadar24 API.
    For now, it falls back to CSV loading.
    """

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize client.

        Args:
            api_key: API key for FlightRadar24 (optional)
        """
        self.api_key = api_key or os.getenv("FLIGHTRADAR24_API_KEY")
        self.enabled = self.api_key is not None

    def get_flights(self, lat: float, lon: float, radius_km: int = 250) -> List[Dict]:
        """
        Get flights in specified radius (stub - would call actual API).

        Args:
            lat: Latitude
            lon: Longitude
            radius_km: Search radius in km

        Returns:
            List of flight dictionaries
        """
        if not self.enabled:
            logger.info("FlightRadar24 API not configured. Using CSV loader.")
            return load_sample_flights()

        logger.warning("FlightRadar24 API client is a stub. Using sample data.")
        return load_sample_flights()


def load_sample_flights(csv_path: str = "sample_data/sample_flights.csv") -> List[Dict]:
    """
    Load flight data from CSV file.

    Args:
        csv_path: Path to CSV file

    Returns:
        List of flight dictionaries
    """
    try:
        df = pd.read_csv(csv_path)

        # Convert to list of dictionaries
        flights = []
        for _, row in df.iterrows():
            flight = {
                "flight_id": row["flight_id"],
                "timestamp_iso": row["timestamp_iso"],
                "lat": row["lat"],
                "lon": row["lon"],
                "alt_m": row["alt_m"],
                "speed_m_s": row["speed_m_s"],
                "heading": row["heading"],
                "origin": row.get("origin", ""),
                "destination": row.get("destination", "")
            }
            flights.append(flight)

        logger.info(f"Loaded {len(flights)} flights from {csv_path}")
        return flights

    except FileNotFoundError:
        logger.error(f"Flight data file not found: {csv_path}")
        return []
    except Exception as e:
        logger.error(f"Error loading flight data: {e}")
        return []


def fetch_flights_for_training(csv_path: str = "sample_data/sample_flights.csv") -> pd.DataFrame:
    """
    Load flights for training (returns DataFrame).

    Args:
        csv_path: Path to training data CSV

    Returns:
        DataFrame with flight data
    """
    try:
        df = pd.read_csv(csv_path)
        logger.info(f"Loaded {len(df)} rows for training")
        return df
    except Exception as e:
        logger.error(f"Error loading training data: {e}")
        return pd.DataFrame()
