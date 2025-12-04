"""Simple labeler to synthesize labels for pair candidates.

This labeler marks a pair as positive (1) if the CPA distance is below a threshold
within a future time window. The labeler uses feature builder outputs to compute
the label deterministically so it's easy to run over replay data.
"""
from typing import Dict, Any

def label_from_features(feat: Dict[str, Any], cpa_distance_threshold_m: float = 500.0, tcpa_max_s: float = 600.0) -> int:
    """Return 1 if pair is labeled as a potential conflict, else 0.

    - cpa_distance_threshold_m: distance at CPA under which it's considered hazardous
    - tcpa_max_s: only consider CPA events within this many seconds
    """
    try:
        cpa = float(feat.get('cpa_distance_m', 1e9))
        tcpa = float(feat.get('tcpa_s', 1e9))
    except Exception:
        return 0
    if tcpa <= tcpa_max_s and cpa <= cpa_distance_threshold_m:
        return 1
    return 0
