"""Training pipeline for flight safety model."""

import sys
import logging
import numpy as np
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.data.fetcher import fetch_flights_for_training
from src.data.preprocess import preprocess_dataframe, generate_synthetic_training_data
from src.models.model_utils import train_model, evaluate_model, save_model, get_feature_importance

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Model save path
MODEL_PATH = "src/models/artifacts/model.joblib"


def main():
    """Main training pipeline."""
    logger.info("=" * 60)
    logger.info("Flight Safety Alert - Model Training")
    logger.info("=" * 60)

    # Step 1: Load training data
    logger.info("\nStep 1: Loading training data...")
    try:
        df = fetch_flights_for_training("sample_data/sample_flights.csv")
        if df.empty:
            logger.warning("Sample data not found or empty. Generating synthetic data...")
            df = generate_synthetic_training_data(n_samples=200)
    except Exception as e:
        logger.error(f"Error loading data: {e}")
        logger.info("Generating synthetic data instead...")
        df = generate_synthetic_training_data(n_samples=200)

    if df.empty:
        logger.error("No training data available. Exiting.")
        return False

    logger.info(f"Loaded {len(df)} samples for training")

    # Step 2: Preprocess data
    logger.info("\nStep 2: Preprocessing features...")
    try:
        X, y = preprocess_dataframe(df, label_col="close_approach")
    except KeyError:
        logger.warning("'close_approach' column not found. Generating labels...")
        df["close_approach"] = np.random.choice([0, 1], size=len(df), p=[0.8, 0.2])
        X, y = preprocess_dataframe(df, label_col="close_approach")

    if X.shape[0] == 0:
        logger.error("No valid training samples. Exiting.")
        return False

    # Step 3: Train-test split
    logger.info("\nStep 3: Splitting data...")
    from sklearn.model_selection import train_test_split

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    logger.info(f"Training set size: {len(X_train)}")
    logger.info(f"Test set size: {len(X_test)}")
    logger.info(f"Training set class distribution: {np.bincount(y_train)}")
    logger.info(f"Test set class distribution: {np.bincount(y_test)}")

    # Step 4: Train model
    logger.info("\nStep 4: Training RandomForest model...")
    model = train_model(X_train, y_train, n_estimators=100, max_depth=10)

    # Step 5: Evaluate model
    logger.info("\nStep 5: Evaluating model...")
    metrics = evaluate_model(model, X_test, y_test)

    logger.info(f"Accuracy: {metrics['accuracy']:.4f}")
    logger.info(f"ROC-AUC: {metrics['roc_auc']:.4f}")
    logger.info(f"Precision: {metrics['precision']:.4f}")
    logger.info(f"Recall: {metrics['recall']:.4f}")
    logger.info(f"Confusion Matrix:\n{metrics['confusion_matrix']}")

    # Step 6: Feature importance
    logger.info("\nStep 6: Feature importance:")
    feature_importance = get_feature_importance(model)
    for feature, importance in sorted(feature_importance.items(), key=lambda x: x[1], reverse=True):
        logger.info(f"  {feature}: {importance:.4f}")

    # Step 7: Save model
    logger.info(f"\nStep 7: Saving model to {MODEL_PATH}...")
    Path(MODEL_PATH).parent.mkdir(parents=True, exist_ok=True)
    if save_model(model, MODEL_PATH):
        logger.info("Model saved successfully!")
    else:
        logger.error("Failed to save model!")
        return False

    logger.info("\n" + "=" * 60)
    logger.info("Training complete!")
    logger.info("=" * 60)

    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
