"""Training pipeline for flight safety model using XGBoost or RandomForest."""

import sys
import logging
import numpy as np
import json
import asyncio
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import joblib
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, roc_auc_score, precision_score, recall_score, confusion_matrix

try:
    from xgboost import XGBClassifier
    _XGBOOST_AVAILABLE = True
except Exception:
    from sklearn.ensemble import RandomForestClassifier as XGBClassifier
    _XGBOOST_AVAILABLE = False

from src.app.ingest_worker import IngestWorker
from src.data.opensky_client import load_sample_csv
from src.models.feature_builder import build_pair_features, vectorize_features
from src.models.labeler import label_from_features

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Model save path
MODEL_PATH = "src/models/artifacts/model.joblib"


def generate_training_pairs(n_pairs: int = 500) -> tuple:
    """Generate training pairs from sample CSV using ingest worker.

    Returns (X, y) where X is feature matrix and y is labels.
    """
    logger.info("Loading sample flights...")
    worker = IngestWorker()
    
    try:
        pairs = asyncio.run(worker.run_once("sample_data/sample_flights.csv"))
    except Exception:
        logger.warning("Ingest failed; using synthetic fallback")
        pairs = [(f"a_{i}", f"b_{i}") for i in range(min(n_pairs, 100))]
    
    # Reload sample and build enriched map
    raw_states = list(load_sample_csv("sample_data/sample_flights.csv"))
    enriched_map = {}
    for s in raw_states:
        enriched = {
            "lat": s.latitude or 0.0,
            "lon": s.longitude or 0.0,
            "baro_altitude": s.baro_altitude or 0.0,
            "velocity": s.velocity or 0.0,
            "heading": s.heading or 0.0,
        }
        sid = s.icao24 + ":" + (s.callsign or "") + ":" + str(s.time_position or "")
        enriched_map[sid] = enriched
    
    # Build features and labels
    features = []
    labels = []
    for a, b in pairs[:n_pairs]:
        try:
            f = build_pair_features((a, b), enriched_map)
            y = label_from_features(f)
            features.append(f)
            labels.append(y)
        except Exception:
            continue
    
    if not features:
        logger.warning("No valid pairs generated; using synthetic data")
        # Synthetic fallback
        features = []
        labels = []
        for _ in range(100):
            dist = np.random.uniform(100, 5000)
            alt = np.random.uniform(-500, 500)
            spd = np.random.uniform(-50, 50)
            hdg = np.random.uniform(0, 360)
            tcpa = np.random.uniform(0, 600)
            cpa = np.random.uniform(100, 3000)
            features.append({
                "distance_m": dist,
                "delta_alt_m": alt,
                "delta_speed_m_s": spd,
                "heading_diff_deg": hdg,
                "tcpa_s": tcpa,
                "cpa_distance_m": cpa,
            })
            # Conflict if tcpa < 300 and cpa < 500
            labels.append(1 if (tcpa < 300 and cpa < 500) else 0)
    
    X = vectorize_features(features)
    y = np.array(labels, dtype=int)
    logger.info(f"Generated {len(features)} training pairs. Class dist: {np.bincount(y)}")
    return X, y


def main(n_estimators: int = 100, max_depth: int = 6, learning_rate: float = 0.1):
    """Main XGBoost training pipeline.

    Args:
        n_estimators: Number of boosting rounds
        max_depth: Max tree depth
        learning_rate: Learning rate eta
    """
    logger.info("=" * 60)
    if _XGBOOST_AVAILABLE:
        logger.info("Flight Safety Alert - XGBoost Training")
    else:
        logger.info("Flight Safety Alert - RandomForest Training (XGBoost unavailable)")
    logger.info("=" * 60)

    # Step 1: Generate training pairs from sample data
    logger.info("\nStep 1: Generating training pairs...")
    try:
        X, y = generate_training_pairs(n_pairs=500)
    except Exception as e:
        logger.error(f"Error generating training pairs: {e}")
        return False

    if X.shape[0] == 0:
        logger.error("No training samples. Exiting.")
        return False
    
    logger.info(f"Loaded {X.shape[0]} training samples with {X.shape[1]} features")

    # Step 2: Train-test split
    logger.info("\nStep 2: Splitting data (80/20)...")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    logger.info(f"Training set size: {len(X_train)}")
    logger.info(f"Test set size: {len(X_test)}")
    logger.info(f"Training class distribution: {np.bincount(y_train)}")
    logger.info(f"Test class distribution: {np.bincount(y_test)}")

    # Step 3: Train model
    logger.info(f"\nStep 3: Training model (n_est={n_estimators}, depth={max_depth}, lr={learning_rate})...")
    if _XGBOOST_AVAILABLE:
        model = XGBClassifier(
            n_estimators=n_estimators,
            max_depth=max_depth,
            learning_rate=learning_rate,
            random_state=42,
            verbosity=0,
        )
    else:
        model = XGBClassifier(
            n_estimators=n_estimators,
            max_depth=max_depth,
            random_state=42,
        )
    
    model.fit(X_train, y_train)
    logger.info("Training complete!")

    # Step 4: Evaluate model
    logger.info("\nStep 4: Evaluating model...")
    y_pred = model.predict(X_test)
    y_pred_proba = model.predict_proba(X_test)[:, 1]

    acc = accuracy_score(y_test, y_pred)
    roc = roc_auc_score(y_test, y_pred_proba)
    prec = precision_score(y_test, y_pred, zero_division=0)
    rec = recall_score(y_test, y_pred, zero_division=0)
    cm = confusion_matrix(y_test, y_pred)

    logger.info(f"Accuracy:  {acc:.4f}")
    logger.info(f"ROC-AUC:   {roc:.4f}")
    logger.info(f"Precision: {prec:.4f}")
    logger.info(f"Recall:    {rec:.4f}")
    logger.info(f"Confusion Matrix:\n{cm}")

    # Step 5: Feature importance
    logger.info("\nStep 5: Feature importance:")
    feature_names = ["distance_m", "delta_alt_m", "delta_speed_m_s", "heading_diff_deg", "tcpa_s", "cpa_distance_m"]
    try:
        importances = model.feature_importances_
        for name, imp in sorted(zip(feature_names, importances), key=lambda x: x[1], reverse=True):
            logger.info(f"  {name}: {imp:.4f}")
    except Exception:
        logger.debug("Feature importance not available")

    # Step 6: Save model
    logger.info(f"\nStep 6: Saving model to {MODEL_PATH}...")
    Path(MODEL_PATH).parent.mkdir(parents=True, exist_ok=True)
    try:
        joblib.dump(model, MODEL_PATH)
        logger.info("Model saved successfully!")
    except Exception as e:
        logger.error(f"Failed to save model: {e}")
        return False

    # Step 7: Generate model card
    logger.info(f"\nStep 7: Generating model_card.json...")
    model_card = {
        "name": "flight-safety-xgboost",
        "type": "XGBoost" if _XGBOOST_AVAILABLE else "RandomForest",
        "task": "binary-classification",
        "description": "Predicts aircraft close-approach risk from pairwise flight states",
        "metrics": {
            "accuracy": float(acc),
            "roc_auc": float(roc),
            "precision": float(prec),
            "recall": float(rec),
        },
        "hyperparameters": {
            "n_estimators": n_estimators,
            "max_depth": max_depth,
            "learning_rate": learning_rate,
        },
        "features": feature_names,
        "train_samples": len(X_train),
        "test_samples": len(X_test),
    }
    card_path = Path(MODEL_PATH).parent / "model_card.json"
    with open(card_path, "w") as f:
        json.dump(model_card, f, indent=2)
    logger.info(f"Model card saved to {card_path}")

    logger.info("\n" + "=" * 60)
    logger.info("Training complete!")
    logger.info("=" * 60)

    return True


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Train XGBoost model for flight safety prediction")
    parser.add_argument("--n-estimators", type=int, default=100, help="Number of boosting rounds")
    parser.add_argument("--max-depth", type=int, default=6, help="Max tree depth")
    parser.add_argument("--learning-rate", type=float, default=0.1, help="Learning rate eta")
    args = parser.parse_args()
    success = main(n_estimators=args.n_estimators, max_depth=args.max_depth, learning_rate=args.learning_rate)
    sys.exit(0 if success else 1)
