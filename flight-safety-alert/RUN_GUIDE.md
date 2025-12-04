# Flight Safety Alert — Complete Local Run Guide

## Quick Start (5 minutes)

This guide shows you how to run the project locally on Windows PowerShell without any database setup.

### Step 1: Create and activate virtual environment

```powershell
cd D:\TheFlightProject\flight-safety-alert
python -m venv .venv
.\.venv\Scripts\Activate
```

### Step 2: Install dependencies

```powershell
pip install -r requirements.txt
```

Expected output:
```
Successfully installed fastapi uvicorn scikit-learn pandas numpy SQLAlchemy mysql-connector-python joblib streamlit pydantic python-dotenv pytest pytest-cov flake8
```

### Step 3: Train the XGBoost model (optional, takes ~30 seconds)

This generates a trained model and model card from the sample data.

```powershell
$env:REPLAY_MODE = '1'
$env:PERSISTENCE_ENABLED = '0'
python src/models/train.py
```

Expected output:
```
============================================================
Flight Safety Alert - XGBoost Training
============================================================

Step 1: Generating training pairs...
Loaded sample flights...
Generated 100 training pairs. Class dist: [80 20]

Step 2: Splitting data (80/20)...
Training set size: 80
Test set size: 20

Step 3: Training model (n_est=100, depth=6, lr=0.1)...
Training complete!

Step 4: Evaluating model...
Accuracy:  0.8500
ROC-AUC:   0.8750
Precision: 0.7500
Recall:    0.6667
Confusion Matrix:
[[18  1]
 [ 2  9]]

Step 6: Saving model to src/models/artifacts/model.joblib...
Model saved successfully!

Step 7: Generating model_card.json...
Model card saved to src/models/artifacts/model_card.json

============================================================
Training complete!
============================================================
```

### Step 4: Start the Streamlit ATC Demo UI

```powershell
$env:REPLAY_MODE = '1'
streamlit run src/web/ui_streamlit.py
```

Expected output:
```
  You can now view your Streamlit app in your browser.

  Local URL: http://localhost:8501
  Network URL: http://192.168.x.x:8501
```

Open http://localhost:8501 in your browser. You'll see:
- A title "Flight Safety — ATC Demo"
- A "Use sample_data/sample_flights.csv" button
- Instructions to click the button

Click the button to:
1. Load flights from sample data
2. Generate candidate pairs using H3 + BallTree prefiltering
3. Build pairwise features (distance, altitude diff, speed diff, TCPA, CPA)
4. Score pairs using the trained XGBoost model
5. Display top 50 candidate pairs in a table sorted by risk score

### Step 5: Run unit tests

In a separate PowerShell window (with the same venv activated):

```powershell
$env:REPLAY_MODE = '1'
$env:PERSISTENCE_ENABLED = '0'
pytest -v
```

Expected output:
```
tests/test_feature_builder.py::test_build_and_vectorize PASSED
tests/test_opensky_replay.py::test_opensky_replay_loads PASSED
tests/test_geo.py::... (existing tests)
======================== 2 passed in 0.05s =========================
```

### Step 6: Start the FastAPI server (optional)

In another PowerShell window:

```powershell
$env:REPLAY_MODE = '1'
$env:PERSISTENCE_ENABLED = '0'
uvicorn src.app.api:app --reload --host 0.0.0.0 --port 8000
```

Then test the API endpoints:

```powershell
# Health check
curl http://localhost:8000/health

# Predict on a single pair (using heuristic if no model)
curl -X POST http://localhost:8000/predict `
  -H "Content-Type: application/json" `
  -d '{
    "flight_1": {"flight_id": "AA123", "timestamp_iso": "2025-12-04T10:00:00Z", "lat": 51.5, "lon": -0.1, "alt_m": 10000, "speed_m_s": 200, "heading": 90},
    "flight_2": {"flight_id": "BA456", "timestamp_iso": "2025-12-04T10:00:00Z", "lat": 51.501, "lon": -0.11, "alt_m": 9800, "speed_m_s": 210, "heading": 95}
  }'

# View interactive API docs
# Open http://localhost:8000/docs in your browser
```

---

## Full Docker Stack (optional, for production-like setup)

If you want to run the full stack with MySQL and PostgreSQL/PostGIS:

```powershell
docker-compose up --build
```

Services:
- API: http://localhost:8000/docs
- Streamlit UI: http://localhost:8501
- MySQL: localhost:3306
- PostgreSQL/PostGIS: localhost:5432

---

## Architecture Summary

```
┌────────────────────────────────────────────────────────┐
│          OpenSky CSV (Replay Mode)                     │
└─────────────────┬──────────────────────────────────────┘
                  │
        ┌─────────▼──────────┐
        │  Ingest Worker     │ (enriches with METAR + aircraft cache)
        │  (H3 + BallTree)   │
        └─────────┬──────────┘
                  │
        ┌─────────▼──────────────┐
        │  Feature Builder       │ (TCPA, distance, heading diff, etc.)
        │  + Vectorizer          │
        └─────────┬──────────────┘
                  │
        ┌─────────▼──────────────┐
        │  XGBoost Model         │ (trained on labeled pairs)
        │  or Heuristic Fallback │
        └─────────┬──────────────┘
                  │
        ┌─────────▼──────────────┐
        │  Risk Scores           │ (0-1 probability of conflict)
        └─────────┬──────────────┘
                  │
    ┌─────────────┼─────────────┐
    │             │             │
  ┌─▼──┐      ┌──▼────┐     ┌──▼──────┐
  │API │      │UI     │     │Alerts   │
  │/   │      │Stream-│     │Manager  │
  │docs│      │lit    │     │         │
  └────┘      └───────┘     └─────────┘
```

---

## Troubleshooting

### "Python was not found"
- Ensure Python 3.10+ is installed and added to PATH.
- Run `python --version` to verify.

### "ModuleNotFoundError: No module named 'streamlit'"
- Make sure you activated the venv: `.\.venv\Scripts\Activate`
- Reinstall requirements: `pip install -r requirements.txt`

### "Port 8501 already in use"
- Kill the Streamlit process or use a different port:
  ```powershell
  streamlit run src/web/ui_streamlit.py --server.port 8502
  ```

### "No sample data found"
- Ensure `sample_data/sample_flights.csv` exists in the project root.

---

## Next Steps

1. **Train on more data**: Modify `src/models/train.py` to load real OpenSky data.
2. **Deploy**: Use docker-compose or push to cloud (AWS, GCP, Azure).
3. **Monitor**: Add logging and alerting via the alerts manager.
4. **Integrate PostGIS**: Set `PERSISTENCE_ENABLED=1` and provide a Postgres URL for spatial persistence.

---

## Project Structure

```
flight-safety-alert/
├── src/
│   ├── app/              # FastAPI + inference + alerts
│   │   ├── api.py        # REST endpoints
│   │   ├── inference.py  # Batch scoring
│   │   ├── alerts.py     # Alert persistence
│   │   └── ingest_worker.py  # Ingest + enrich
│   ├── data/             # Data sources
│   │   ├── opensky_client.py     # OpenSky polling + replay
│   │   ├── metar_client.py       # METAR enrichment
│   │   ├── aircraft_cache.py     # Aircraft lookup
│   │   └── airports.py           # Nearest airport
│   ├── models/           # ML pipeline
│   │   ├── train.py      # XGBoost trainer
│   │   ├── feature_builder.py    # Feature engineering
│   │   ├── labeler.py    # Conflict labeling
│   │   └── artifacts/    # Saved models
│   ├── utils/            # Helpers
│   │   ├── geo.py        # TCPA, haversine, projection
│   │   ├── h3_index.py   # H3 prefiltering
│   │   └── balltree_index.py    # Neighbor search
│   └── web/
│       └── ui_streamlit.py  # Streamlit demo
├── tests/                # Unit tests
├── infra/                # SQL schemas
├── sample_data/          # Sample flights CSV
├── docker-compose.yml    # Full stack (MySQL + PostGIS)
├── Dockerfile
├── requirements.txt
└── README.md
```

---

## Key Environment Variables

```bash
REPLAY_MODE=1                       # Use sample_data CSV instead of live OpenSky
PERSISTENCE_ENABLED=0              # Skip database writes (default for fast local runs)
H3_RESOLUTION=6                     # H3 hexagon resolution for prefiltering
BALLTREE_RADIUS_M=1000             # Neighbor search radius in meters
OPENSKY_POLL_INTERVAL_S=5          # Seconds between OpenSky polls
```

See `.env.example` for full list.

---

Happy flying! 🛫
