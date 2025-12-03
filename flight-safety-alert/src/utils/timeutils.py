"""Time utility functions."""

from datetime import datetime, timezone
from typing import Optional


def parse_iso_timestamp(timestamp_str: str) -> Optional[datetime]:
    """
    Parse ISO 8601 timestamp string.

    Args:
        timestamp_str: ISO format timestamp (e.g., "2025-12-03T10:30:00Z")

    Returns:
        datetime object or None if parsing fails
    """
    try:
        # Handle both with and without 'Z' suffix
        if timestamp_str.endswith('Z'):
            timestamp_str = timestamp_str[:-1] + '+00:00'

        return datetime.fromisoformat(timestamp_str)
    except Exception:
        return None


def get_current_iso_timestamp() -> str:
    """
    Get current timestamp in ISO 8601 format.

    Returns:
        Current timestamp as ISO string
    """
    return datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')


def seconds_between(timestamp1: str, timestamp2: str) -> Optional[float]:
    """
    Calculate seconds between two ISO timestamps.

    Args:
        timestamp1: First ISO timestamp
        timestamp2: Second ISO timestamp

    Returns:
        Number of seconds or None if parsing fails
    """
    dt1 = parse_iso_timestamp(timestamp1)
    dt2 = parse_iso_timestamp(timestamp2)

    if dt1 is None or dt2 is None:
        return None

    delta = abs((dt2 - dt1).total_seconds())
    return delta
