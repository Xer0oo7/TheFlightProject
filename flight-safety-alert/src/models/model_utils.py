"""Model utilities for training, saving, and loading."""

import logging
import joblib
import numpy as np
from pathlib import Path
from typing import Tuple, Dict, Any
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, roc_auc_score, precision_score, recall_score, confusion_matrix

logger = logging.getLogger(__name__)


def train_model(X_train: np.ndarray, y_train: np.ndarray,
                n_estimators: int = 100, max_depth: int = 10, random_state: int = 42) -> RandomForestClassifier:
    """
    Train a RandomForest classifier.

    Args:
        X_train: Training features
        y_train: Training labels
        n_estimators: Number of trees
        max_depth: Maximum tree depth
        random_state: Random seed

    Returns:
        Trained model
    """
    logger.info(f"Training RandomForest with {n_estimators} estimators...")

    model = RandomForestClassifier(
        n_estimators=n_estimators,
        max_depth=max_depth,
        random_state=random_state,
        n_jobs=-1,
        verbose=1
    )

    model.fit(X_train, y_train)

    logger.info("Training complete!")

    return model


def evaluate_model(model: RandomForestClassifier, X_test: np.ndarray, y_test: np.ndarray) -> Dict[str, float]:
    """
    Evaluate model on test data.

    Args:
        model: Trained model
        X_test: Test features
        y_test: Test labels

    Returns:
        Dictionary of metrics
    """
    y_pred = model.predict(X_test)
    y_pred_proba = model.predict_proba(X_test)[:, 1]

    accuracy = accuracy_score(y_test, y_pred)
    roc_auc = roc_auc_score(y_test, y_pred_proba)
    precision = precision_score(y_test, y_pred, zero_division=0)
    recall = recall_score(y_test, y_pred, zero_division=0)
    cm = confusion_matrix(y_test, y_pred)

    metrics = {
        "accuracy": accuracy,
        "roc_auc": roc_auc,
        "precision": precision,
        "recall": recall,
        "confusion_matrix": cm.tolist(),
        "n_samples": len(y_test)
    }

    return metrics


def save_model(model: RandomForestClassifier, filepath: str) -> bool:
    """
    Save model to disk using joblib.

    Args:
        model: Model to save
        filepath: Path to save file

    Returns:
        True if successful
    """
    try:
        # Create directory if needed
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)

        joblib.dump(model, filepath)
        logger.info(f"Model saved to {filepath}")
        return True
    except Exception as e:
        logger.error(f"Error saving model: {e}")
        return False


def load_model(filepath: str) -> RandomForestClassifier:
    """
    Load model from disk.

    Args:
        filepath: Path to model file

    Returns:
        Loaded model or None
    """
    try:
        model = joblib.load(filepath)
        logger.info(f"Model loaded from {filepath}")
        return model
    except Exception as e:
        logger.error(f"Error loading model: {e}")
        return None


def get_feature_importance(model: RandomForestClassifier) -> Dict[str, float]:
    """
    Get feature importance scores from trained model.

    Args:
        model: Trained RandomForest model

    Returns:
        Dictionary mapping feature names to importance scores
    """
    feature_names = [
        "distance_km",
        "altitude_diff_m",
        "speed_diff_m_s",
        "heading_diff_deg",
        "time_to_conflict_s"
    ]

    importance = model.feature_importances_

    feature_importance = {name: float(score) for name, score in zip(feature_names, importance)}

    return feature_importance
