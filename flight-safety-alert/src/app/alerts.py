"""Simple alerts manager with in-memory storage and optional persistence."""
from typing import Dict, Any, Optional, List
import time

_alerts: Dict[str, Dict[str, Any]] = {}


def create_alert(alert_id: str, payload: Dict[str, Any]):
    _alerts[alert_id] = {"payload": payload, "created_at": time.time(), "ack": False}
    return _alerts[alert_id]


def get_alert(alert_id: str) -> Optional[Dict[str, Any]]:
    return _alerts.get(alert_id)


def list_alerts() -> List[Dict[str, Any]]:
    return [{"id": k, **v} for k, v in _alerts.items()]


def ack_alert(alert_id: str) -> bool:
    a = _alerts.get(alert_id)
    if not a:
        return False
    a["ack"] = True
    return True


def clear_alert(alert_id: str) -> bool:
    return _alerts.pop(alert_id, None) is not None
