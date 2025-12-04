#!/usr/bin/env python
"""
Flight Safety Alert - Complete Project Runner

This script:
1. Sets up environment variables for REPLAY_MODE
2. Trains an XGBoost model on sample data
3. Launches the Streamlit ATC demo UI

Run with: python run_project.py
"""

import os
import sys
import subprocess
import time
from pathlib import Path

# Set project root
PROJECT_ROOT = Path(__file__).parent.absolute()
sys.path.insert(0, str(PROJECT_ROOT))

# Configure environment for offline replay
os.environ["REPLAY_MODE"] = "1"
os.environ["PERSISTENCE_ENABLED"] = "0"
os.environ["PYTHONUNBUFFERED"] = "1"

print("\n" + "=" * 70)
print("FLIGHT SAFETY ALERT - PROJECT RUNNER")
print("=" * 70)
print(f"Project root: {PROJECT_ROOT}")
print(f"REPLAY_MODE: {os.environ.get('REPLAY_MODE')}")
print(f"PERSISTENCE_ENABLED: {os.environ.get('PERSISTENCE_ENABLED')}")
print("=" * 70 + "\n")

# Step 1: Train model
print("\n[STEP 1] Training XGBoost Model...")
print("-" * 70)

try:
    from src.models.train import main as train_main
    
    # Train with default hyperparameters
    success = train_main(n_estimators=100, max_depth=6, learning_rate=0.1)
    
    if not success:
        print("\n⚠️  Training failed, but continuing with heuristic fallback...")
    else:
        print("\n✅ Model training completed successfully!")
        # Check if model file exists
        model_path = PROJECT_ROOT / "src" / "models" / "artifacts" / "model.joblib"
        card_path = PROJECT_ROOT / "src" / "models" / "artifacts" / "model_card.json"
        if model_path.exists():
            print(f"   Model saved: {model_path}")
        if card_path.exists():
            print(f"   Model card: {card_path}")
            
except Exception as e:
    print(f"\n⚠️  Training error (will use heuristic fallback): {e}")
    import traceback
    traceback.print_exc()

# Step 2: Run tests (optional, quick validation)
print("\n\n[STEP 2] Running quick validation tests...")
print("-" * 70)

try:
    # Test imports
    from src.data.opensky_client import load_sample_csv
    from src.models.feature_builder import build_pair_features, vectorize_features
    from src.app.ingest_worker import IngestWorker
    
    # Quick test
    print("✅ All core modules imported successfully")
    
    # Try loading sample data
    states = list(load_sample_csv(str(PROJECT_ROOT / "sample_data" / "sample_flights.csv")))
    print(f"✅ Sample data loaded: {len(states)} flight states")
    
except Exception as e:
    print(f"⚠️  Validation error: {e}")

# Step 3: Launch Streamlit UI
print("\n\n[STEP 3] Launching Streamlit ATC Demo UI...")
print("-" * 70)
print("\nStreamlit will open in your default browser at http://localhost:8501")
print("If it doesn't open automatically, manually navigate to that URL.")
print("\nTo stop the server, press Ctrl+C in the terminal.")
print("\n" + "=" * 70 + "\n")

try:
    # Launch Streamlit
    streamlit_path = PROJECT_ROOT / "src" / "web" / "ui_streamlit.py"
    
    # Use subprocess to run streamlit
    cmd = [
        sys.executable,
        "-m", "streamlit",
        "run",
        str(streamlit_path),
        "--server.port=8501",
        "--server.address=127.0.0.1",
    ]
    
    print(f"Running: {' '.join(cmd)}\n")
    subprocess.run(cmd, cwd=str(PROJECT_ROOT))
    
except KeyboardInterrupt:
    print("\n\nStreamlit server stopped by user.")
except Exception as e:
    print(f"\n❌ Error launching Streamlit: {e}")
    print("\nTroubleshooting:")
    print("1. Ensure streamlit is installed: pip install streamlit")
    print("2. Try running manually: streamlit run src/web/ui_streamlit.py")
    sys.exit(1)

print("\n" + "=" * 70)
print("Flight Safety Alert project completed!")
print("=" * 70 + "\n")
