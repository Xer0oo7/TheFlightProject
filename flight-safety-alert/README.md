# Flight Safety Alert System

A machine learning-based system that predicts potential close approaches between two flights within the next 30 minutes and sends real-time alerts.

## Overview

This project implements a binary classification model trained on flight trajectory data to predict whether two aircraft are at risk of coming too close together. It exposes predictions via a REST API and includes a Streamlit web UI for interactive demonstrations.

### Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Flight Safety Alert                       │
├──────────────────┬──────────────────┬──────────────────┐
│   FastAPI REST   │   Streamlit UI   │  ML Model        │
│   /predict       │   (Demo)         │  (RandomForest)  │
└────────┬─────────┴────────┬─────────┴────────┬─────────┘
         │                  │                  │
         └──────────────────┴──────────────────┘
                    │
        ┌───────────┴───────────┐
        │                       │
    ┌─────────┐          ┌──────────────┐
    │ MySQL   │          │ Model/Data   │
    │ Database│          │ Artifacts    │
    └─────────┘          └──────────────┘
```

## Project Structure

```
flight-safety-alert/
├── src/
│   ├── app/           # FastAPI application
│   │   ├── api.py     # REST endpoints
│   │   ├── inference.py # Model inference
│   │   └── db.py      # Database layer
│   ├── data/          # Data processing
│   │   ├── fetcher.py # FlightRadar24 client / CSV loader
│   │   └── preprocess.py # Feature engineering
│   ├── models/        # ML pipeline
│   │   ├── train.py   # Training script
│   │   ├── predict.py # CLI prediction
│   │   └── model_utils.py # Model I/O
│   ├── utils/         # Utility functions
│   │   ├── geo.py     # Geographic calculations
│   │   └── timeutils.py # Time utilities
│   └── web/
│       └── ui.py      # Streamlit dashboard
├── tests/             # Unit tests
├── sample_data/       # Sample flight data (CSV)
├── infra/             # Infrastructure (SQL init)
└── .github/workflows/ # CI/CD pipeline
```

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Python 3.10+ (for local development)
- Git

### Run with Docker Compose

```bash
# Build and start all services
docker-compose up --build

# The API will be available at http://localhost:8000
# API docs at http://localhost:8000/docs
# Streamlit UI at http://localhost:8501
```

### Local Development Setup

```bash
# Create a virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Set environment variables
export FLASK_ENV=development
export DATABASE_URL=mysql://root:password@localhost:3306/flight_db
# On Windows:
set FLASK_ENV=development
set DATABASE_URL=mysql://root:password@localhost:3306/flight_db
```

### Training the Model

```bash
# Train on sample data
python src/models/train.py

# The trained model will be saved to: src/models/artifacts/model.joblib
# Output will show accuracy and ROC-AUC metrics
```

### Running Unit Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# Run specific test file
pytest tests/test_geo.py -v
```

### API Endpoints

#### POST /predict

Predict risk score for a pair of flights.

**Request:**
```json
{
  "flight_1": {
    "flight_id": "AA123",
    "timestamp_iso": "2025-12-03T10:30:00Z",
    "lat": 40.7128,
    "lon": -74.0060,
    "alt_m": 10668,
    "speed_m_s": 250.0,
    "heading": 180.0
  },
  "flight_2": {
    "flight_id": "UA456",
    "timestamp_iso": "2025-12-03T10:30:00Z",
    "lat": 40.7200,
    "lon": -74.0100,
    "alt_m": 10700,
    "speed_m_s": 240.0,
    "heading": 270.0
  }
}
```

**Response:**
```json
{
  "risk_probability": 0.72,
  "recommended_action": "monitor",
  "flight_1_id": "AA123",
  "flight_2_id": "UA456",
  "distance_km": 0.85,
  "altitude_diff_m": 32
}
```

#### GET /health

Check API health status.

**Response:**
```json
{
  "status": "healthy"
}
```

## Running the Web UI

```bash
# Start Streamlit app (requires API running on port 8000)
streamlit run src/web/ui.py

# Open browser to http://localhost:8501
```

## Features Extracted

The model uses the following engineered features:

- **Great-circle distance** between two aircraft
- **Altitude difference** between two aircraft
- **Relative speed** (speed differential)
- **Heading difference** between flight paths
- **Time-to-conflict heuristic** (estimated collision time)

## Model Details

- **Algorithm:** RandomForestClassifier
- **Training Data:** Sample flight pairs with labels (0=safe, 1=at-risk)
- **Classes:** Binary (safe/at-risk)
- **Serialization:** joblib
- **Metrics:** Accuracy, ROC-AUC, Precision, Recall

## New / Demo Notes

This repository now includes:

- Ingestion replay support (`REPLAY_MODE`) using `sample_data/sample_flights.csv`.
- H3 prefilter and BallTree indexing for candidate generation.
- A simple Streamlit ATC demo at `src/web/ui_streamlit.py` that runs locally without the API.
- Feature builder and labeler for constructing training rows from candidate pairs.

Quick local (no DB) demo:

```powershell
# 1) install
python -m venv .venv; .\.venv\Scripts\Activate; pip install -r requirements.txt

# 2) run ingest worker once (uses REPLAY_MODE by default)
python -c "import sys; sys.path.insert(0, r'd:/TheFlightProject/flight-safety-alert'); from src.app.ingest_worker import IngestWorker; import asyncio; asyncio.run(IngestWorker().run_once())"

# 3) run Streamlit demo
streamlit run src/web/ui_streamlit.py
```

Unit tests added for feature builder and OpenSky replay. Run `pytest -q` to execute them.

## Environment Variables

```
DATABASE_URL=mysql://root:password@localhost:3306/flight_db
API_HOST=0.0.0.0
API_PORT=8000
LOG_LEVEL=INFO
MODEL_PATH=src/models/artifacts/model.joblib
```

## Development

### Code Quality

```bash
# Run linting
flake8 src tests --max-line-length=120

# Run type checking (if using mypy)
# mypy src --ignore-missing-imports
```

### Database Schema

The MySQL database includes a `flights` table with columns:
- `flight_id` (varchar)
- `timestamp_iso` (datetime)
- `latitude` (float)
- `longitude` (float)
- `altitude_m` (int)
- `speed_m_s` (float)
- `heading` (float)
- `origin` (varchar)
- `destination` (varchar)

See `infra/mysql-init.sql` for full schema.

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Testing Requirements

All PRs must:
- Pass `pytest tests/` with >80% coverage
- Pass `flake8` linting
- Include docstrings for new functions

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## References

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [scikit-learn Classifiers](https://scikit-learn.org/stable/)
- [Streamlit Documentation](https://docs.streamlit.io/)
- [Great-Circle Distance Formula](https://en.wikipedia.org/wiki/Great-circle_distance)

## Troubleshooting

### "Connection refused" to MySQL
Ensure MySQL is running via `docker-compose up`. Wait 10-15 seconds for MySQL to initialize.

### Model not found error
Run `python src/models/train.py` first to generate the model artifact.

### Port already in use
Change port mappings in `docker-compose.yml` or stop conflicting services:
```bash
# Find and stop service on port 8000
lsof -i :8000
kill -9 <PID>
```

## Author

Flight Safety Alert Team

## Support

For issues and questions, please open an issue in the repository.
