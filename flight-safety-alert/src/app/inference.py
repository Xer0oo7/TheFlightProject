"""Model inference engine for flight safety predictions."""

import os
import logging
from pathlib import Path
from typing import Dict, Tuple, List, Any
import joblib
import numpy as np
from src.data.preprocess import extract_features
from src.models.feature_builder import vectorize_features

logger = logging.getLogger(__name__)

# Model path from environment or default
MODEL_PATH = os.getenv("MODEL_PATH", "src/models/artifacts/model.joblib")


class InferenceEngine:
    """Load and manage model for inference."""

    _model = None
    _model_loaded = False

    @classmethod
    def load_model(cls):
        """Load model from disk if not already loaded."""
        if cls._model_loaded and cls._model is not None:
            return cls._model

        try:
            if Path(MODEL_PATH).exists():
                cls._model = joblib.load(MODEL_PATH)
                cls._model_loaded = True
                logger.info(f"Model loaded from {MODEL_PATH}")
            else:
                logger.warning(f"Model file not found at {MODEL_PATH}. "
                               "Train the model first with: python src/models/train.py")
                cls._model = None
                cls._model_loaded = True
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            cls._model = None
            cls._model_loaded = True

        return cls._model

    @classmethod
    def predict_pair(cls, flight_1: Dict, flight_2: Dict) -> Tuple[float, float]:
        """
        Predict risk probability for a pair of flights.

        Args:
            flight_1: Dictionary with keys: lat, lon, alt_m, speed_m_s, heading, timestamp_iso
            flight_2: Dictionary with keys: lat, lon, alt_m, speed_m_s, heading, timestamp_iso

        Returns:
            Tuple of (risk_probability, confidence)
        """
        model = cls.load_model()
        if model is None:
            logger.warning("Model not available. Returning default prediction (0.5)")
            return 0.5, 0.0

        try:
            # Extract features from the flight pair
            features = extract_features(flight_1, flight_2)

            # Reshape for model (single sample)
            X = np.array(features).reshape(1, -1)

            # Get prediction probability
            prob = model.predict_proba(X)[0][1]  # Probability of class 1 (at-risk)

            logger.debug(f"Prediction: {prob:.4f}")
            return float(prob), 1.0

        except Exception as e:
            logger.error(f"Prediction error: {e}")
            return 0.5, 0.0

    @classmethod
    def predict_batch(cls, pair_features: List[Dict[str, Any]]) -> List[float]:
        """Predict scores for a batch of pair feature dictionaries.

        This method vectorizes features and uses the loaded model if available.
        If no model is present, a lightweight heuristic is used.
        """
        model = cls.load_model()
        if not pair_features:
            return []

        X = vectorize_features(pair_features)

        # heuristic fallback when no model
        if model is None:
            scores = []
            for row in X:
                dist = float(row[0])
                tcpa = float(row[4])
                cpa = float(row[5])
                score = 0.0
                if tcpa > 0:
                    score += 1.0 / (1.0 + tcpa)
                if cpa > 0:
                    score += 1.0 / (1.0 + cpa)
                score += 1.0 / (1.0 + dist)
                scores.append(float(score))
            return scores

        try:
            probs = model.predict_proba(X)
            if probs.shape[1] >= 2:
                return list(probs[:, 1])
            return list(np.asarray(probs).ravel())
        except Exception:
            preds = model.predict(X)
            return [float(p) for p in preds]

    @classmethod
    def is_healthy(cls) -> bool:
        """Check if model is loaded and ready."""
        return cls._model is not None


def predict_pair(flight_1: Dict, flight_2: Dict) -> float:
    """
    Convenience function to predict risk for a flight pair.

    Args:
        flight_1: Flight 1 state dictionary
        flight_2: Flight 2 state dictionary

    Returns:
        Risk probability (0-1)
    """
    prob, _ = InferenceEngine.predict_pair(flight_1, flight_2)
    return prob


# Eager load model on import
InferenceEngine.load_model()
